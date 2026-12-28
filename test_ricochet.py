"""Exercise lateral requests, cooldown and decision determinism without devices."""

import math
import unittest

from league import ARC
from ricochet import LIBRARY, Ricochet
from selfplay import load
from selfplay_replay import audit_log


@unittest.skipUnless(LIBRARY.is_file(), "Build .local/intercept.so per RICOCHET.md")
class RicochetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = load(LIBRARY.parents[1] / "selfplay_runs/attack/net-3.npz")

    def test_incoming(self):
        def trace():
            player = Ricochet(ARC, 35, 50, weights=self.weights)
            targets = []
            pan = ARC.pan_of_y(240)
            for i in range(14):
                t = i / 30
                p = None if i == 6 else (450 - 29 * i, 190 + 6 * i)
                goal = player.update(t, p, pan)
                self.assertLessEqual(player.bounds[0], goal)
                self.assertLessEqual(goal, player.bounds[1])
                if t < player.lock:
                    self.assertLessEqual(abs(pan - goal), 3.000001)
                targets.append(goal)
                self.assertAlmostEqual(player.commands[-1], math.radians(goal))
                pan += (goal - pan) * 0.25
            self.assertGreater(player.accepted, 0)
            self.assertLessEqual(player.accepted, player.searches)
            return targets

        self.assertEqual(trace(), trace())

    def test_replay_and_veto(self):
        for options in (dict(weights=self.weights), dict(fixed=2)):
            checked = audit_log(Ricochet, **options)
            self.assertEqual(checked["violations"], 0)
            self.assertEqual(checked["frames"], 3578)
            if "fixed" in options:
                self.assertEqual(checked["pulses"], 0)
            else:
                self.assertGreater(checked["pulses"], 0)
