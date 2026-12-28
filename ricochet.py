"""Simulation-only guarded self-play policy with a short pan lookahead."""

import ctypes as ct
import math
from collections import deque
from functools import cache
from pathlib import Path

from attacking import Attacker

LIBRARY = Path(__file__).resolve().parent / ".local" / "intercept.so"


@cache
def solver():
    if not LIBRARY.is_file():
        raise RuntimeError("Build .local/intercept.so first. See RICOCHET.md")
    fn = ct.CDLL(str(LIBRARY)).intercept
    ptr = ct.POINTER(ct.c_double)
    fn.argtypes = [ptr, ptr]
    fn.restype = ct.c_double
    return fn


class Ricochet(Attacker):
    """Adjust the lateral intercept. Only the frozen network can permit a pulse."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.commands = deque(maxlen=2)
        self.searches = self.accepted = 0

    def decide(self, t, pan, sy, x, y, vx, vy):
        base, pulse = super().decide(t, pan, sy, x, y, vx, vy)
        if (
            t < self.lock
            or x < 145
            or vx > -280
            or self.hit["eta"] > 0.57
            or x + vx * 0.112 < 98
        ):
            return base, pulse
        scale = self.arc.sign * math.pi / 180
        angle, rate = pan * scale, self.pan_rate * scale
        # The first approach can have only one past request. Use the measured
        # angle as the other prior in the lag estimate.
        old, recent = ([angle, angle] + list(self.commands))[-2:]
        # Estimate velocity at the end of the last measurement interval.
        rate += min(3.5, max(-3.5, 75 * (old - angle) - 3.55 * rate)) * 0.25
        args = (ct.c_double * 16)(
            *self.arc.q,
            self.lo,
            self.hi,
            x,
            y,
            vx,
            vy,
            angle,
            rate,
            old,
            recent,
            base * scale,
            72 if len(self.hist) < 3 else 43,
        )
        score = ct.c_double()
        self.searches += 1
        goal = solver()(args, ct.byref(score)) / scale
        if score.value > 0.6:
            self.accepted += 1
            return goal, pulse
        return base, pulse

    def update(self, t, p, pan, hand=None):
        result = super().update(t, p, pan, hand)
        if p is not None and self.hist and self.hist[-1][0] == t and t >= self.lock:
            x, y = p
            vx, vy = self.v
            if x >= 350 and vx > 0:
                # Prepare for a wide return on the opposite half. Fold one
                # dissipative bounce and leave room between bat and rail.
                z = (y - 240) + vy * min(0.24, max(0, (700 - x) / max(100, vx)))
                if z > 205:
                    z = 205 - 0.72 * (z - 205)
                if z < -205:
                    z = -205 - 0.72 * (z + 205)
                lane = min(self.hi, max(self.lo, 240 + min(110, max(-110, z * 0.72))))
                self.target = result = self.arc.pan_of_y(lane)
        self.commands.append(math.radians(result * self.arc.sign))
        return result
