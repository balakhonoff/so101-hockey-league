"""Simulation-only, semi-Markov policy. No device or simulator imports."""

import math

import numpy as np

from players import CFG, PunchPolicy

# Each macro controls an incoming puck until it leaves or turns around.
# Pan choices are relative to the goal centre or the estimated contact lane.
# The second decision can veto a 15 mm pulse, never force one.
PLAYS = ("guard", "block", "inside", "outside", "sweep", "counter")
ACTIONS = tuple((p, pulse) for p in PLAYS for pulse in (False, True))


def qvalues(weights, state):
    w1, b1, w2, b2 = weights
    return np.tanh(np.asarray(state) @ w1 + b1) @ w2 + b2


class Rally(PunchPolicy):
    def __init__(self, *args, weights=None, explore=0.0, rng=None, fixed=None):
        super().__init__(*args)
        self.weights, self.explore, self.rng = weights, explore, rng
        self.fixed = fixed
        self.action = None
        self.last_seen = -math.inf
        self.history = []
        self.pulses = 0
        self.prev_pan = None
        self.lock = -math.inf
        self.side = 1
        self.lo = max(122.0, self.arc._y[0] + CFG["edge"])
        self.hi = min(358.0, self.arc._y[-1] - CFG["edge"])
        self.bounds = sorted(map(self.arc.pan_of_y, (self.lo, self.hi)))

    def select(self, features):
        if self.fixed is not None:
            return self.fixed
        if self.explore and self.rng.random() < self.explore:
            return self.rng.randrange(len(ACTIONS))
        return int(np.argmax(qvalues(self.weights, features)))

    def decide(self, t, pan, sy, x, y, vx, vy):
        # Unfold the projected path to roughly one combined radius in front
        # of the bat. Use only the delayed positions accepted by Punch.
        eta = self.hit["eta"]
        touch = eta - 74.0 / max(1.0, -vx)
        span = 480 - 2 * self.rp
        yc = (
            self.rp
            + span
            - abs((y + vy * max(touch, 0.0) - self.rp) % (2 * span) - span)
        )
        if self.action is None or t - self.last_seen > 0.16:
            self.side = 1 if yc >= self.gy else -1
            s = self.side
            state = np.clip(
                [
                    (x - 400) / 240,
                    (y - self.gy) * s / 180,
                    -vx / 1300,
                    vy * s / 1100,
                    (sy - self.gy) * s / 120,
                    (yc - self.gy) * s / 160,
                    (self.hit["y"] - self.gy) * s / 160,
                    (touch - 0.18) / 0.18,
                    (yc - sy) * s / 120,
                    self.pan_rate * s / 200,
                    (t - self.again) / 0.45 if t < self.again else 0.0,
                    abs(y - self.gy) / 175,
                    abs(vy) / 1100,
                ],
                -2.0,
                2.0,
            )
            self.action = self.select(state)
            self.history.append((t, state, self.action))
        self.last_seen = t
        kind, pulse = ACTIONS[self.action]
        if kind == "guard":
            aim = self.gy + 0.38 * (yc - self.gy)
        elif kind == "block":
            aim = self.hit["y"]
        elif kind == "inside":
            aim = yc - self.side * 34
        elif kind == "outside":
            aim = yc + self.side * 32
        elif kind == "sweep":
            aim = yc + self.side * (-82 if touch > 0.222 else 100)
        else:
            aim = yc - self.side * (-66 if touch > 0.215 else 82)
        return self.arc.pan_of_y(aim), pulse

    def update(self, t, p, pan, hand=None):
        self.pan_rate = (
            0.0
            if not self.prev_pan or t <= self.prev_pan[0]
            else (pan - self.prev_pan[1]) / (t - self.prev_pan[0])
        )
        self.prev_pan = (t, pan)
        again = self.again
        goal = super().update(t, p, pan, hand)
        _, sy = self.arc.xy(pan)
        permit = False
        if self.hit:
            _, x, y = self.hist[-1]
            vx, vy = self.v
            if self.hit["eta"] < 0.62:
                goal, permit = self.decide(t, pan, sy, x, y, vx, vy)
                self.mode = "block"
        elif p is not None:
            self.action = None
            if self.mode == "shadow" and len(self.hist) == 1 and 225 < p[0] < 620:
                goal = self.arc.pan_of_y(p[1])
        # Additional guard: don't combine a pulse with fast lateral travel,
        # a rail-adjacent mallet, or a large pan request during extension.
        if self.hit and self.hit.get("punch"):
            if (
                permit
                and self.lo < sy < self.hi
                and abs(self.pan_rate) < 85.0
                and abs(goal - pan) < CFG["near"]
                and self.hit["touch"] >= -0.04
            ):
                self.lock = t + 0.21
                self.pulses += 1
            else:
                self.again = again
                self.hit.pop("punch")
        if t < self.lock:
            goal = min(pan + 3.0, max(pan - 3.0, goal))
        self.target = max(self.bounds[0], min(self.bounds[1], goal))
        return self.target
