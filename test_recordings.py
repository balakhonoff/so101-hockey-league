import unittest
from calibration import fit_arc, tracking
from replay import evaluate
import numpy as np


class RecordedData(unittest.TestCase):
    def test_sweep(self):
        error, sign, _, used = fit_arc()
        self.assertGreater(used, 450)
        self.assertLess(error, 6.0)
        self.assertEqual(sign, 1)

    def test_tracking(self):
        old, new = tracking()
        self.assertAlmostEqual(old, 2.60, places=2)
        self.assertAlmostEqual(new, 1.34, places=2)

    def test_policy(self):
        errors, expected, actual = evaluate()
        self.assertEqual(len(errors), 3578)
        self.assertLess(np.median(errors), 0.05)
        self.assertEqual(len(expected & actual), 34)
