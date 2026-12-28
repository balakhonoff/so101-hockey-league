"""Second policy. Choose a run-up for a slow puck and a response to an approach."""

import math

import numpy as np

from rally_policy import Rally

# Incoming action pairs use the same pulse veto as Rally.
# Slow actions 0..5 represent run-up and follow-through in rink units.
SWINGS = ((70, 65), (110, 85), (115, 160), (170, 160), (145, 80), (45, 15))


class Attacker(Rally):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.follow = 90.0
        self.swing_choice = None
        self.swing_end = -1.0
        self.launch = False

    def select_swing(self, state):
        if self.fixed is not None:
            return self.fixed % len(SWINGS)
        if self.explore and self.rng.random() < self.explore:
            return self.rng.randrange(len(SWINGS))
        from rally_policy import qvalues

        return int(np.argmax(qvalues(self.weights, state)[: len(SWINGS)]))

    def hittable(self, x, y, sy):
        c = self.contact(x, y, sy)
        return c is not None and c[2] >= 0.15

    def swing(self, t, x, y, sy):
        if (
            self.plan is None or t - self.plan[0] > 1.5 or abs(self.plan[3] - y) > 40
        ) and t > self.swing_end:
            contact = self.contact(x, y, sy)
            if contact:
                side, meet, quality = contact
                vx, vy = self.v
                gap = x - self.arc_x(y)
                state = np.clip(
                    [
                        -1.5,
                        (y - self.gy) * side / 150.0,
                        (gap - 63) / 20.0,
                        vy * side / 250.0,
                        (sy - self.gy) * side / 120.0,
                        (meet - self.gy) * side / 110.0,
                        side,
                        -1.8,
                        (meet - sy) * side / 150.0,
                        quality * 2.0,
                        vx / 240.0,
                        abs(y - self.gy) / 110.0,
                        -1.5,
                    ],
                    -2.0,
                    2.0,
                )
                a = self.select_swing(state)
                self.history.append((t, state, a))
                self.run, self.follow = SWINGS[a]
                self.swing_choice = a
                self.swing_end = t + 0.4
        mode, goal = super().swing(t, x, y, sy)
        if mode == "strike" and self.plan:
            _, side, _, _, _, meet = self.plan
            goal = self.arc.pan_of_y(meet + side * self.follow)
        return mode, goal

    def decide(self, t, pan, sy, x, y, vx, vy):
        # Same features and gates as the pilot. Replace passive cover and
        # fixed sweeps with a contact estimate including dissipative rebounds.
        i = len(self.history)
        base, pulse = super().decide(t, pan, sy, x, y, vx, vy)
        if len(self.history) != i:
            self.launch = False
        eta = self.hit["eta"]
        touch = eta - 61.0 / max(1.0, -vx)
        lane = y + max(touch, 0.0) * vy
        if lane < self.rp:
            lane = self.rp + 0.72 * (self.rp - lane)
        if lane > 480 - self.rp:
            lane = 480 - self.rp - 0.72 * (lane - (480 - self.rp))
        option = self.action // 2
        sign = self.side
        if option == 0:
            # Aim between first possible contact and a central block.
            aim = 0.54 * lane + 0.46 * self.hit["y"]
        elif option == 1:
            return base, pulse
        elif option in (2, 3):
            aim = lane + sign * (-21 if option == 2 else 22)
        else:
            direction = sign if option == 4 else -sign
            self.launch |= touch < 0.203
            aim = lane + direction * (90 if self.launch else -122)
            if touch < 0.09:
                aim = lane
        return self.arc.pan_of_y(aim), pulse

    def update(self, t, p, pan, hand=None):
        result = super().update(t, p, pan, hand)
        if p is not None and self.hist and self.hist[-1][0] == t and t >= self.lock:
            _, x, y = self.hist[-1]
            # A puck already behind the arc can be swept into our own goal.
            if x < self.arc_x(y) - 5.0 and self.v[0] < 100:
                self.target = min(self.bounds[1], max(self.bounds[0], pan))
                self.mode = "wait"
                result = self.target
        return result


class Pressure:
    """Training signal from a simulator referee. Never passed into inference."""

    def __init__(self):
        self.peak = 0.0
        self.side = 0
        self.previous = None
        self.events = []

    def __call__(self, now, d):
        vx, vy = d.qvel[12], d.qvel[13]
        x = d.qpos[12]
        speed = math.hypot(vx, vy)
        if speed > self.peak:
            self.peak = speed
            self.side = 1 if x < 0.24 else -1
        # A small bonus for a fast return across the centre line.
        if self.previous is not None and (
            self.previous < 0.24 <= x or self.previous > 0.24 >= x
        ):
            self.events.append(
                (now / 1000.0, 1 if vx > 0 else -1, min(1.0, abs(vx) / 1.45) ** 2)
            )
        self.previous = x

    def returns(self, t, side, r, ms, invalid):
        if invalid or self.peak > 3.0:
            return (-0.26 if self.side == side else 0.0) * math.exp(
                -0.55 * (ms / 1000 - t)
            )
        base = r * math.exp(-0.45 * (ms / 1000 - t))
        for when, direction, power in self.events:
            if t + 0.11 < when < t + 1.3 and direction == side:
                return base + 0.095 * power * math.exp(-0.4 * (when - t))
        return base
