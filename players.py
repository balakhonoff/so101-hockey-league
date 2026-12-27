"""Frozen strategy snapshots. Only simulated observations and time."""

import math
from collections import deque
import numpy as np

L, W, Y0, Y1 = 800, 480, 9, 472
CFG = dict(
    stroke=15.0,
    trigger=0.135,
    out=0.16,
    gain=32,
    meet=14.0,
    delay=0.055,
    near=8.0,
    edge=50.0,
)


class Arc:
    """Striker centre on the rink for a pan angle: a rigid circle about the pan axis.

    x = cx + a*cos(p) - b*sin(p), y = cy + a*sin(p) + b*cos(p), p = sign*pan.
    """

    def __init__(self, q, sign, lo, hi):
        self.q, self.sign, self.lo, self.hi = np.asarray(q, float), sign, lo, hi
        self.radius = float(np.hypot(self.q[2], self.q[3]))
        self.pans = np.linspace(lo, hi, 400)
        self.xs, self.ys = self.xy(self.pans)
        order = np.argsort(self.ys)
        self._y, self._pan, self._x = self.ys[order], self.pans[order], self.xs[order]
        if np.any(np.diff(self._y) <= 0) or abs(self.ys[-1] - self.ys[0]) < 0.5 * W:
            raise RuntimeError("Striker path does not cross the rink")

    def xy(self, pan):
        p = np.radians(self.sign * np.asarray(pan, float))
        cx, cy, a, b = self.q
        return cx + a * np.cos(p) - b * np.sin(p), cy + a * np.sin(p) + b * np.cos(p)

    def pan_of_y(self, y):
        return float(np.interp(y, self._y, self._pan))

    def x_of_y(self, y):
        return float(np.interp(y, self._y, self._x))


class Predictor:
    """Puck observations in, pan target out. No hardware, so recorded games can be replayed through it."""

    def __init__(self, arc, puck_radius, striker_radius):
        self.arc, self.rp = arc, puck_radius
        self.reach = puck_radius + striker_radius
        self.gy = (Y0 + Y1) / 2
        self.home = arc.pan_of_y(self.gy)
        self.xc = arc.x_of_y(self.gy)
        self.hist = deque(maxlen=4)
        self.v = (0.0, 0.0)
        self.pending = None  # a detection far from the track, waiting for confirmation
        self.unseen = None  # since when
        self.goal_check = None  # (who, deadline): the puck may have gone in
        self.score = dict(robot=0, human=0)
        self.events = []
        self.mode, self.target, self.hit = "home", self.home, None

    def arc_x(self, y):
        return self.arc.x_of_y(min(max(y, self.arc._y[0]), self.arc._y[-1]))

    def crossing(self, x, y, vx, vy):
        """Where and when an incoming puck centre meets the striker path, rail bounces unfolded."""
        span = Y1 - Y0 - 2 * self.rp
        yc = y
        for _ in range(3):
            eta = (x - self.arc_x(yc)) / -vx
            yc = (
                Y0
                + self.rp
                + span
                - abs((y + vy * eta - Y0 - self.rp) % (2 * span) - span)
            )
        return yc, eta

    def observe(self, t, p):
        """Track the puck. Returns the accepted position or None."""
        if p is not None and self.hist:
            lt, lx, ly = self.hist[-1]
            if np.hypot(p[0] - lx, p[1] - ly) > 120 + 9000 * (t - lt):
                # Too far to be the same puck: a hand, or the puck put back after a goal.
                if (
                    self.pending
                    and np.hypot(p[0] - self.pending[1], p[1] - self.pending[2]) < 250
                ):
                    self.hist.clear()
                    self.hist.append(self.pending)
                else:
                    self.pending = (t, *p)
                    p = None
        if p is None:
            if self.unseen is None:
                self.unseen = t
                if self.hist:
                    lt, lx, ly = self.hist[-1]
                    vx = self.v[0]
                    if lx < 330 and vx < -300:
                        self.goal_check = ("human", t + 0.6)
                    elif lx > 620 and vx > 600:
                        self.goal_check = ("robot", t + 1.0)
            return None
        self.pending = None
        self.unseen = None
        if self.goal_check:
            who = self.goal_check[0]
            # Seen again on the side where it vanished: it bounced out, no goal.
            if (who == "human" and p[0] < 450) or (who == "robot" and p[0] > 350):
                self.goal_check = None
        if self.hist and t - self.hist[-1][0] > 0.15:
            self.hist.clear()
        self.hist.append((t, *p))
        vx = vy = 0.0
        if len(self.hist) >= 2:
            (ta, xa, ya), (tb, xb, yb) = self.hist[-2], self.hist[-1]
            vx, vy = (xb - xa) / (tb - ta), (yb - ya) / (tb - ta)
            if len(self.hist) >= 3:
                tc, xc, yc = self.hist[-3]
                wx, wy = (xb - xc) / (tb - tc), (yb - yc) / (tb - tc)
                # Same straight segment (no bounce in between): average over two frames.
                if (
                    np.hypot(xa - (xc + wx * (ta - tc)), ya - (yc + wy * (ta - tc)))
                    < 10
                ):
                    vx, vy = wx, wy
        self.v = vx, vy
        return p

    def update(self, t, p, pan):
        arc = self.arc
        p = self.observe(t, p)
        if self.goal_check and t > self.goal_check[1]:
            who = self.goal_check[0]
            self.score[who] += 1
            self.events.append(f"GOAL {who}")
            self.goal_check = None
            self.hist.clear()
        self.hit = None
        if p is None:
            if self.unseen is not None and t - self.unseen > 0.25:
                self.mode, self.target = "home", self.home
            return self.target
        x, y = p
        vx, vy = self.v
        speed = float(np.hypot(vx, vy))
        sy = float(arc.xy(pan)[1])
        d = x - self.arc_x(y)  # how far in front of the striker path
        if vx < -150 and d > 0:
            yc, eta = self.crossing(x, y, vx, vy)
            if eta < 1.2:
                self.hit = dict(y=round(yc), eta=round(eta, 3))
                self.mode, self.target = "block", arc.pan_of_y(yc)
                return self.target
        if speed < 400 and x < 330:
            if 0.3 * self.reach < d < 0.95 * self.reach:
                # Slow puck just in front of the path: sweep through it, away from the striker's side.
                side = 1 if sy < y else -1
                self.mode, self.target = (
                    "strike",
                    arc.pan_of_y(y + side * (self.reach + 70)),
                )
            elif d <= 0.3 * self.reach:
                self.mode, self.target = (
                    "wait",
                    pan,
                )  # puck behind the path: do not push it into our goal
            else:
                self.mode, self.target = "guard", arc.pan_of_y(y)
            return self.target
        # Stand on the line from the puck to the centre of the goal mouth.
        k = min(1.0, max(0.0, (self.xc - 3) / (max(x, self.xc + 1) - 3)))
        self.mode, self.target = (
            "shadow",
            arc.pan_of_y(self.gy + min(80.0, max(-80.0, (y - self.gy) * k))),
        )
        return self.target


class Striker:
    """Puck and hand observations in, pan target out. No hardware, so recorded games can be replayed through it."""

    def __init__(self, arc, puck_radius, striker_radius):
        self.arc, self.rp = arc, puck_radius
        self.reach = puck_radius + striker_radius
        self.gy = (Y0 + Y1) / 2
        self.home = arc.pan_of_y(self.gy)
        self.xc = arc.x_of_y(self.gy)
        self.hist = deque(maxlen=4)
        self.v = (0.0, 0.0)
        self.pending = None  # a detection far from the track, waiting for confirmation
        self.unseen = None  # since when
        self.vanished = None  # (x, vx) when the puck was last seen, until judged
        self.hands = deque(maxlen=3)
        self.read = None  # (until, y): where the hand says the shot will go
        self.use_hand = False
        self.plan = None  # swing in progress: [since, side, start y, puck y, sweeping]
        self.rest = 0.0  # no new swing before this time
        self.run = 110.0  # run-up before contact, rink units
        self.score = dict(robot=0, human=0)
        self.events = []
        self.mode, self.target, self.hit = "home", self.home, None

    def arc_x(self, y):
        return self.arc.x_of_y(min(max(y, self.arc._y[0]), self.arc._y[-1]))

    def crossing(self, x, y, vx, vy):
        """Where and when an incoming puck centre meets the striker path, rail bounces unfolded."""
        span = Y1 - Y0 - 2 * self.rp
        yc = y
        for _ in range(3):
            eta = (x - self.arc_x(yc)) / -vx
            yc = (
                Y0
                + self.rp
                + span
                - abs((y + vy * eta - Y0 - self.rp) % (2 * span) - span)
            )
        return yc, eta

    def observe(self, t, p):
        """Track the puck. Returns the accepted position or None."""
        if p is not None and self.hist:
            lt, lx, ly = self.hist[-1]
            if np.hypot(p[0] - lx, p[1] - ly) > 120 + 9000 * (t - lt):
                # Too far to be the same puck: a hand, or the puck put back after a goal.
                if (
                    self.pending
                    and np.hypot(p[0] - self.pending[1], p[1] - self.pending[2]) < 250
                ):
                    self.hist.clear()
                    self.hist.append(self.pending)
                else:
                    self.pending = (t, *p)
                    p = None
        if p is None:
            if self.unseen is None:
                self.unseen = t
                if self.hist:
                    self.vanished = (self.hist[-1][1], self.v[0])
            elif self.vanished and t - self.unseen > 1.2:
                # A blocked puck shows up again within half a second. One that stays
                # away this long went into a goal, on the side it was flying to.
                x, vx = self.vanished
                who = (
                    "human"
                    if x < 450 and vx < -200
                    else "robot"
                    if x > 450 and vx > 200
                    else None
                )
                if who:
                    self.score[who] += 1
                    self.events.append(f"GOAL {who}")
                self.vanished = None
                self.hist.clear()
            return None
        self.pending = None
        self.unseen = None
        self.vanished = None
        if self.hist and t - self.hist[-1][0] > 0.15:
            self.hist.clear()
        self.hist.append((t, *p))
        vx = vy = 0.0
        if len(self.hist) >= 2:
            (ta, xa, ya), (tb, xb, yb) = self.hist[-2], self.hist[-1]
            vx, vy = (xb - xa) / (tb - ta), (yb - ya) / (tb - ta)
            if len(self.hist) >= 3:
                tc, xc, yc = self.hist[-3]
                wx, wy = (xb - xc) / (tb - tc), (yb - yc) / (tb - tc)
                # Same straight segment (no bounce in between): average over two frames.
                if (
                    np.hypot(xa - (xc + wx * (ta - tc)), ya - (yc + wy * (ta - tc)))
                    < 10
                ):
                    vx, vy = wx, wy
        self.v = vx, vy
        return p

    def swing(self, t, y, d, sy):
        """Hit a slow puck that lies in front of the path: back off for a run-up, then sweep through it.

        The striker moves across the table, so the puck leaves along the line of
        centres at contact: forward and to the side the striker travels to. The
        speed it gets grows with the striker speed at contact, hence the run-up.
        """
        lo, hi = self.arc._y[0], self.arc._y[-1]
        touch = float(
            np.sqrt(max(0.0, self.reach**2 - d**2))
        )  # |striker y - puck y| at contact
        if self.plan is None or t - self.plan[0] > 1.5 or abs(self.plan[3] - y) > 40:
            # Back off on the side the striker is on (never cross the puck slowly); +1 = travel toward larger y.
            side = +1 if sy < y else -1
            start = min(hi, max(lo, y - side * (touch + self.run)))
            self.plan = [t, side, start, y, False]
        _, side, start, _, go = self.plan
        if not go and (abs(sy - start) < 10 or t - self.plan[0] > 0.6):
            self.plan[4] = go = True
            self.plan[0] = t
        if not go:
            return "windup", self.arc.pan_of_y(start)
        if (sy - (y + side * touch)) * side > 25 or t - self.plan[0] > 0.5:
            # Past the puck (or it never moved): give the puck time to leave before the next try.
            self.plan, self.rest = None, t + 0.4
            return "shadow", self.target
        return "strike", self.arc.pan_of_y(min(hi, max(lo, y + side * (touch + 90))))

    def read_hand(self, t, p, hand):
        """A hand rushing at a resting puck shows the direction of the shot before the puck moves."""
        if hand is None:
            self.hands.clear()
        else:
            if self.hands and t - self.hands[-1][0] > 0.08:
                self.hands.clear()
            self.hands.append((t, *hand[0]))
            if p is not None and len(self.hands) >= 2 and np.hypot(*self.v) < 600:
                (ta, xa, ya), (tb, xb, yb) = self.hands[-2], self.hands[-1]
                hx, hy = (xb - xa) / (tb - ta), (yb - ya) / (tb - ta)
                speed = float(np.hypot(hx, hy))
                gx, gy = p[0] - hand[1][0], p[1] - hand[1][1]
                gap = float(np.hypot(gx, gy))
                if (
                    speed > 1200
                    and hx < -0.25 * speed
                    and gap < 350
                    and (hx * gx + hy * gy) > 0.5 * speed * gap
                ):
                    yc, _ = self.crossing(p[0], p[1], hx, hy)
                    self.read = (t + 0.2, yc)
        if self.read and t > self.read[0]:
            self.read = None
        return self.read and self.read[1]

    def update(self, t, p, pan, hand=None):
        arc = self.arc
        p = self.observe(t, p)
        # Measured 2026-12-27: the hand enters the rink only 1-2 frames before the puck
        # moves and its direction does not predict the shot, so the read stays off.
        guess = self.read_hand(t, p, hand) if self.use_hand else None
        self.hit = None
        if p is None:
            if guess is not None:
                self.mode, self.target = (
                    "read",
                    self.home + 0.6 * (arc.pan_of_y(guess) - self.home),
                )
            elif self.unseen is not None and t - self.unseen > 0.25:
                self.mode, self.target = "home", self.home
            return self.target
        x, y = p
        vx, vy = self.v
        speed = float(np.hypot(vx, vy))
        sy = float(arc.xy(pan)[1])
        d = x - self.arc_x(y)  # how far in front of the striker path
        # Default place: on the line from the puck to the centre of the goal mouth.
        k = min(1.0, max(0.0, (self.xc - 3) / (max(x, self.xc + 1) - 3)))
        line = arc.pan_of_y(self.gy + min(80.0, max(-80.0, (y - self.gy) * k)))
        if vx < -150 and d > 0:
            yc, eta = self.crossing(x, y, vx, vy)
            if eta < 1.2:
                self.plan = None
                self.hit = dict(y=round(yc), eta=round(eta, 3))
                there = arc.pan_of_y(yc)
                # Leave for the predicted point only when the trip has to start: the
                # opponent can still redirect a slow puck, and the middle covers most.
                # A hard shot gets no waiting at all: its first frame underestimates the speed.
                if speed > 1500 or eta <= 0.30 + 0.006 * abs(there - pan):
                    self.mode, self.target = "block", there
                else:
                    self.mode, self.target = "ready", line
                return self.target
        if guess is not None:
            # A read is right about two times in three: go most of the way, keep the middle in reach.
            self.mode, self.target = "read", line + 0.6 * (arc.pan_of_y(guess) - line)
        elif (
            speed < 400
            and x < 330
            and 0.3 * self.reach < d < 0.95 * self.reach
            and t > self.rest
        ):
            self.mode, self.target = self.swing(t, y, d, sy)
        elif speed < 400 and x < 330 and d <= 0.3 * self.reach:
            # Puck behind the path: never sweep over it (own goal). Backing away from it is safe.
            away = (arc.xy(self.home)[1] - sy) * (y - sy) < 0
            self.mode, self.target = "wait", self.home if away else pan
        else:
            self.mode, self.target = "shadow", line
        return self.target


class Current:
    """Puck and hand observations in, pan target out. No hardware, so recorded games can be replayed through it."""

    def __init__(self, arc, puck_radius, striker_radius):
        self.arc, self.rp = arc, puck_radius
        self.reach = puck_radius + striker_radius
        self.gy = (Y0 + Y1) / 2
        self.home = arc.pan_of_y(self.gy)
        self.xc = arc.x_of_y(self.gy)
        self.hist = deque(maxlen=4)
        self.v = (0.0, 0.0)
        self.pending = None  # a detection far from the track, waiting for confirmation
        self.unseen = None  # since when
        self.vanished = None  # (x, vx) when the puck was last seen, until judged
        self.hands = deque(maxlen=3)
        self.read = None  # (until, y): where the hand says the shot will go
        self.use_hand = False
        self.plan = None  # swing in progress: [since, side, start y, puck y, sweeping, striker y at contact]
        self.rest = 0.0  # no new swing before this time
        self.gentle = False  # the swing in progress is a slow push
        self.idle = 0.0  # since when the puck has been resting in the robot's zone
        self.run = 110.0  # run-up before contact, rink units
        self.score = dict(robot=0, human=0)
        self.events = []
        self.mode, self.target, self.hit = "home", self.home, None

    def arc_x(self, y):
        return self.arc.x_of_y(min(max(y, self.arc._y[0]), self.arc._y[-1]))

    def crossing(self, x, y, vx, vy):
        """Where and when an incoming puck centre meets the striker path, rail bounces unfolded."""
        span = Y1 - Y0 - 2 * self.rp
        yc = y
        for _ in range(3):
            eta = (x - self.arc_x(yc)) / -vx
            yc = (
                Y0
                + self.rp
                + span
                - abs((y + vy * eta - Y0 - self.rp) % (2 * span) - span)
            )
        return yc, eta

    def observe(self, t, p):
        """Track the puck. Returns the accepted position or None."""
        if p is not None and self.hist:
            lt, lx, ly = self.hist[-1]
            if np.hypot(p[0] - lx, p[1] - ly) > 120 + 9000 * (t - lt):
                # Too far to be the same puck: a hand, or the puck put back after a goal.
                if (
                    self.pending
                    and np.hypot(p[0] - self.pending[1], p[1] - self.pending[2]) < 250
                ):
                    self.hist.clear()
                    self.hist.append(self.pending)
                else:
                    self.pending = (t, *p)
                    p = None
        if p is None:
            if self.unseen is None:
                self.unseen = t
                if self.hist:
                    self.vanished = (self.hist[-1][1], self.v[0])
            elif self.vanished and t - self.unseen > 1.2:
                # A blocked puck shows up again within half a second. One that stays
                # away this long went into a goal, on the side it was flying to.
                x, vx = self.vanished
                who = (
                    "human"
                    if x < 450 and vx < -200
                    else "robot"
                    if x > 450 and vx > 200
                    else None
                )
                if who:
                    self.score[who] += 1
                    self.events.append(f"GOAL {who}")
                self.vanished = None
                self.hist.clear()
            return None
        self.pending = None
        self.unseen = None
        self.vanished = None
        if self.hist and t - self.hist[-1][0] > 0.15:
            self.hist.clear()
        self.hist.append((t, *p))
        vx = vy = 0.0
        if len(self.hist) >= 2:
            (ta, xa, ya), (tb, xb, yb) = self.hist[-2], self.hist[-1]
            vx, vy = (xb - xa) / (tb - ta), (yb - ya) / (tb - ta)
            if len(self.hist) >= 3:
                tc, xc, yc = self.hist[-3]
                wx, wy = (xb - xc) / (tb - tc), (yb - yc) / (tb - tc)
                # Same straight segment (no bounce in between): average over two frames.
                if (
                    np.hypot(xa - (xc + wx * (ta - tc)), ya - (yc + wy * (ta - tc)))
                    < 10
                ):
                    vx, vy = wx, wy
        self.v = vx, vy
        return p

    def ahead(self, x, y, vx, vy, lead=0.3):
        """Puck position after the time a run-up takes."""
        return x + vx * lead, min(Y1 - self.rp, max(Y0 + self.rp, y + vy * lead))

    def contact(self, x, y, sy):
        """Where a sweep from the striker's present side meets the puck.

        Returns (side, striker y at contact, quality) or None. side +1 = travelling
        toward larger y. quality = share of the striker speed the puck gets in the
        forward direction: (travel direction . line of centres) * forward part of that
        line. Near a side rail the path bends back toward the robot, the line of
        centres then points at the rail and a sweep only pins the puck there.
        """
        ys, xs = self.arc._y, self.arc._x
        inside = np.hypot(xs - x, ys - y) < self.reach
        if not inside.any() or (ys[inside][0] < sy < ys[inside][-1]):
            return None
        side = +1 if sy <= ys[inside][0] else -1
        i = (
            int(np.argmax(inside))
            if side > 0
            else len(ys) - 1 - int(np.argmax(inside[::-1]))
        )
        j = min(len(ys) - 1, max(0, i + side))
        if i == j:
            return None
        travel = np.array([xs[j] - xs[i], ys[j] - ys[i]])
        travel /= np.linalg.norm(travel)
        line = np.array([x - xs[i], y - ys[i]]) / self.reach
        return side, float(ys[i]), float(max(0.0, travel @ line) * max(0.0, line[0]))

    def hittable(self, x, y, sy):
        c = self.contact(x, y, sy)
        return c is not None and c[2] >= 0.25

    def swing(self, t, x, y, sy):
        """Hit a slow puck that lies in front of the path: back off for a run-up, then sweep through it.

        The striker moves across the table, so the puck leaves along the line of
        centres at contact: forward and to the side the striker travels to. The
        speed it gets grows with the striker speed at contact, hence the run-up.
        """
        lo, hi = self.arc._y[0], self.arc._y[-1]
        if self.plan is None or t - self.plan[0] > 1.5 or abs(self.plan[3] - y) > 40:
            c = self.contact(x, y, sy)
            if c is None:
                self.plan = None
                return "shadow", self.target
            side, meet, _ = c
            self.plan = [
                t,
                side,
                min(hi, max(lo, meet - side * self.run)),
                y,
                False,
                meet,
            ]
        elif not self.plan[4]:
            c = self.contact(x, y, sy)
            if c is not None and c[0] == self.plan[1]:
                self.plan[5] = c[1]
        _, side, start, _, go, meet = self.plan
        if not go and (abs(sy - start) < 10 or t - self.plan[0] > 0.6):
            self.plan[4] = go = True
            self.plan[0] = t
        if not go:
            return "windup", self.arc.pan_of_y(start)
        if (sy - meet) * side > 25 or t - self.plan[0] > 0.5:
            # Past the puck (or it never moved): give the puck time to leave before the next try.
            self.plan, self.rest = None, t + 0.4
            return "shadow", self.target
        return "strike", self.arc.pan_of_y(min(hi, max(lo, meet + side * 90)))

    def read_hand(self, t, p, hand):
        """A hand rushing at a resting puck shows the direction of the shot before the puck moves."""
        if hand is None:
            self.hands.clear()
        else:
            if self.hands and t - self.hands[-1][0] > 0.08:
                self.hands.clear()
            self.hands.append((t, *hand[0]))
            if p is not None and len(self.hands) >= 2 and np.hypot(*self.v) < 600:
                (ta, xa, ya), (tb, xb, yb) = self.hands[-2], self.hands[-1]
                hx, hy = (xb - xa) / (tb - ta), (yb - ya) / (tb - ta)
                speed = float(np.hypot(hx, hy))
                gx, gy = p[0] - hand[1][0], p[1] - hand[1][1]
                gap = float(np.hypot(gx, gy))
                if (
                    speed > 1200
                    and hx < -0.25 * speed
                    and gap < 350
                    and (hx * gx + hy * gy) > 0.5 * speed * gap
                ):
                    yc, _ = self.crossing(p[0], p[1], hx, hy)
                    self.read = (t + 0.2, yc)
        if self.read and t > self.read[0]:
            self.read = None
        return self.read and self.read[1]

    def update(self, t, p, pan, hand=None):
        arc = self.arc
        p = self.observe(t, p)
        # Measured 2026-12-27: the hand enters the rink only 1-2 frames before the puck
        # moves and its direction does not predict the shot, so the read stays off.
        guess = self.read_hand(t, p, hand) if self.use_hand else None
        self.hit = None
        if p is None:
            if guess is not None:
                self.mode, self.target = (
                    "read",
                    self.home + 0.6 * (arc.pan_of_y(guess) - self.home),
                )
            elif self.unseen is not None and t - self.unseen > 0.25:
                self.mode, self.target = "home", self.home
            return self.target
        x, y = p
        vx, vy = self.v
        speed = float(np.hypot(vx, vy))
        sy = float(arc.xy(pan)[1])
        d = x - self.arc_x(y)  # how far in front of the striker path
        if speed > 150 or x > 330:
            self.idle = t
        # Default place: on the line from the puck to the centre of the goal mouth.
        k = min(1.0, max(0.0, (self.xc - 3) / (max(x, self.xc + 1) - 3)))
        line = arc.pan_of_y(self.gy + min(80.0, max(-80.0, (y - self.gy) * k)))
        if vx < -150 and d > 0:
            yc, eta = self.crossing(x, y, vx, vy)
            if eta < 1.2:
                self.plan = None
                self.hit = dict(y=round(yc), eta=round(eta, 3))
                there = arc.pan_of_y(yc)
                # Leave for the predicted point only when the trip has to start: the
                # opponent can still redirect a slow puck, and the middle covers most.
                # A hard shot gets no waiting at all: its first frame underestimates the speed.
                if speed > 1500 or eta <= 0.30 + 0.006 * abs(there - pan):
                    self.mode, self.target = "block", there
                else:
                    self.mode, self.target = "ready", line
                return self.target
        if guess is not None:
            # A read is right about two times in three: go most of the way, keep the middle in reach.
            self.mode, self.target = "read", line + 0.6 * (arc.pan_of_y(guess) - line)
        elif self.plan and self.plan[4] and speed < 700:
            # A sweep that has started is finished even if the puck creeps out of the zone meanwhile.
            self.mode, self.target = self.swing(t, x, y, sy)
            if self.gentle and self.mode == "strike":
                self.mode = "nudge"
        elif (
            speed < 400
            and x < 330
            and t > self.rest
            and self.hittable(x, y, sy)
            and self.hittable(*self.ahead(x, y, vx, vy), sy)
        ):
            # Aim at where a creeping puck will be when the striker arrives, not at where it is.
            self.gentle = False
            self.mode, self.target = self.swing(t, *self.ahead(x, y, vx, vy), sy)
        elif (
            speed < 150
            and x < 330
            and t > self.rest
            and t - self.idle > 2.5
            and self.contact(x, y, sy)
        ):
            # The puck has rested for a while where a full sweep would only pin it to the
            # rail. A slow push from the centre side moves it out along the rail.
            self.gentle = True
            self.mode, self.target = self.swing(t, x, y, sy)
            if self.mode == "strike":
                self.mode = "nudge"
        elif speed < 400 and x < 330 and d <= 0.3 * self.reach:
            # Puck behind the path: never sweep over it (own goal). Backing away from it is safe.
            away = (arc.xy(self.home)[1] - sy) * (y - sy) < 0
            self.mode, self.target = "wait", self.home if away else pan
        else:
            self.mode, self.target = "shadow", line
        return self.target


class Aim(Striker):
    """V4. Angle a block towards the nearer corner using the contact normal."""

    def update(self, t, p, pan, hand=None):
        target = super().update(t, p, pan, hand)
        if self.mode != "block" or not self.hit or self.hit["eta"] <= 0.17:
            return target
        vx, vy = self.v
        _, y = p
        yt = self.hit["y"]
        # Keep the original defensive intercept for rail bounces and steep angles.
        if (
            min(y, yt) < 55
            or max(y, yt) > 425
            or abs(yt - y - vy * self.hit["eta"]) > 25
            or abs(vy) > -vx * 1.1
        ):
            return target
        dest = 240 + (-95 if yt < 240 else 95)
        alpha = math.atan2(-vy, -vx)
        beta = math.atan2(dest - yt, L - self.arc_x(yt))
        normal = (alpha + beta) * 0.5
        # The puck contacts the disk before reaching its centre line.
        yy = yt + self.reach * (math.cos(normal) * math.tan(alpha) - math.sin(normal))
        self.target = self.arc.pan_of_y(min(370, max(110, yy)))
        return self.target


class Predict(Striker):
    """V6. Compare reachable pan targets at the predicted crossing time."""

    def update(self, t, p, pan, hand=None):
        target = super().update(t, p, pan, hand)
        if not self.hist or self.hist[-1][0] != t:
            return target
        _, x, y = self.hist[-1]
        if self.mode == "shadow" and len(self.hist) == 1 and 225 < x < 620:
            # Before velocity exists, cover the observed lane rather than waiting.
            self.target = self.arc.pan_of_y(min(self.gy + 110, max(self.gy - 110, y)))
        if self.mode == "block" and self.hit:
            eta = self.hit["eta"]
            if 0.11 < eta < 0.38:
                # Step response proxy after camera and servo latency. Choose the
                # least aggressive candidate which puts the disk near the lane.
                dt = max(0.04, eta - 0.12)
                gain = 1 - (1 + 22 * dt) * math.exp(-22 * dt)
                lo = max(self.arc.lo, pan - 24)
                hi = min(self.arc.hi, pan + 24)

                def loss(a):
                    reached = pan + gain * (a - pan)
                    return (reached - target) ** 2 + 0.025 * (a - target) ** 2

                self.target = min(
                    (
                        max(lo, min(hi, pan + g * (target - pan)))
                        for g in (1.0, 1.35, 1.8, 2.5, 3.5)
                    ),
                    key=loss,
                )
        return self.target


class Recovery:
    """Mix into V6. Never start an attack or increase the command limit."""

    def update(self, t, p, pan, hand=None):
        goal = super().update(t, p, pan, hand)
        if not self.hist or self.hist[-1][0] != t:
            return goal
        _, x, y = self.hist[-1]
        vx, vy = self.v
        if self.mode == "shadow" and x > 260 and vx > 200:
            # Project at most 180 ms toward the other mallet. Fold side bounces.
            span = Y1 - Y0 - 2 * self.rp
            future = y + vy * min(0.18, max(0, (690 - x) / vx))
            end = Y0 + self.rp + span - abs((future - Y0 - self.rp) % (2 * span) - span)
            cover = self.arc.pan_of_y(self.gy + 0.24 * (end - self.gy))
            # Limit the preparation, especially if the previous block is still moving.
            goal = pan + max(-8.0, min(8.0, cover - pan))
        self.target = max(self.arc.lo, min(self.arc.hi, goal))
        return self.target


class PunchPolicy(Current):
    def __init__(self, *args):
        super().__init__(*args)
        self.again = 0.0

    def update(self, t, p, pan, hand=None):
        target = super().update(t, p, pan, hand)
        # self.hit is set only for a puck flying at the striker path. Its eta is the time
        # until the puck centre is on that path; the puck touches the striker earlier, when
        # the centres are still one reach apart, and the picture is already `delay` old.
        if self.hit and t > self.again:
            touch = (
                self.hit["eta"]
                - (self.reach + CFG["meet"]) / max(1.0, -self.v[0])
                - CFG["delay"]
            )
            self.hit["touch"] = round(touch, 3)
        # 2026-12-27: the striker left the gripper on a punch thrown while pan crossed 29
        # degrees at full speed toward the rail. So punch only when the striker is nearly
        # in place and the meeting point is clear of both rails.
        ys = self.arc._y
        calm = (
            self.hit
            and abs(self.arc.pan_of_y(self.hit["y"]) - pan) < CFG["near"]
            and ys[0] + CFG["edge"] < self.hit["y"] < ys[-1] - CFG["edge"]
        )
        if self.hit and t > self.again and touch <= CFG["trigger"] and calm:
            self.again = t + 0.45
            self.hit["punch"] = True

        return target


class PlannerPro(Recovery, Predict):
    pass


class Static:
    mode = "block"
    hit = None

    def __init__(self, arc, *args):
        self.arc = arc
        self.target = arc.pan_of_y(240)

    def update(self, t, p, pan):
        return self.target


class Follower(Static):
    def update(self, t, p, pan):
        if p is not None:
            self.target = self.arc.pan_of_y(p[1])
        return self.target


PLAYERS = dict(
    Static=Static,
    Follower=Follower,
    Predictor=Predictor,
    Striker=Striker,
    Sniper=Aim,
    PlannerPro=PlannerPro,
    Punch=PunchPolicy,
)
