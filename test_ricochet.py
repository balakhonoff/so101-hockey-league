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
        for options in ({"weights": self.weights}, {"fixed": 2}):
            checked = audit_log(Ricochet, **options)
            self.assertEqual(checked["violations"], 0)
            self.assertEqual(checked["frames"], 3578)
            if "fixed" in options:
                self.assertEqual(checked["pulses"], 0)
            else:
                self.assertGreater(checked["pulses"], 0)


class EffectTests(unittest.TestCase):
    def test_resample_starts(self):
        from numpy.random import default_rng

        from ricochet_review import effect

        rng = default_rng(0)
        # One win and a draw in every pair gives +50 per 100 rallies.
        self.assertEqual(effect([1] * 25, rng), (50.0, 50.0, 50.0))
        mid, low, high = effect([2, -2] * 40, rng)
        self.assertEqual(mid, 0)
        self.assertLess(low, 0)
        self.assertGreater(high, 0)
        with self.assertRaises(ValueError):
            effect([], rng)


@unittest.skipUnless(LIBRARY.is_file(), "Build .local/intercept.so per RICOCHET.md")
class HardwareReplayTests(unittest.TestCase):
    def test_recorded_decisions(self):
        from ricochet_real import replay

        result = replay()
        self.assertEqual(result["frames"], 4488)
        self.assertEqual(result["tracked_targets"], 4371)
        self.assertLess(result["max_target_error_deg"], 0.001)
        self.assertEqual(result["request_mismatches"], 0)
        self.assertEqual(result["recorded_requests"], 10)
        self.assertEqual(result["recorded_starts"], 2)
        self.assertEqual(result["recorded_full_commands"], 2)
