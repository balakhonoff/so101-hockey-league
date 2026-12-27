"""Offline checks. No network, controller deployment or hardware."""

import unittest
from cloud.build import source
from cloud.decode import parse, decode
from players import PLAYERS


class Cloud(unittest.TestCase):
    def setUp(self):
        self.line = "LEAGUE_ROW 160 " + ",".join(["0:3000:0:"] * 42) + " 8.5"

    def test_controls(self):
        code = source(160, 161)
        compile(code, "controller", "exec")
        self.assertIn("START_ID=160\nSTOP_ID=161", code)
        self.assertNotIn("sim.data", code)
        self.assertNotIn("CYBERWAVE_API_KEY", code)

    def test_decoding(self):
        data = decode([self.line], 160, 161)
        self.assertEqual(
            {(l, r) for _, l, r, *_ in data},
            {(l, r) for l in PLAYERS for r in PLAYERS if l != r},
        )
        self.assertEqual(
            data[:2],
            [
                (160, "Static", "Follower", 0, 3000, 0, ""),
                (160, "Follower", "Static", 0, 3000, 0, ""),
            ],
        )
        with self.assertRaises(ValueError):
            decode([self.line] * 2, 160, 162)
        with self.assertRaises(ValueError):
            decode([self.line], 160, 162)
        for bad in ["2:3000:0:", "0:12:0:", "1:5000:0:", "1:13:3:", "0:3000:0:bad", ""]:
            with self.assertRaises(ValueError):
                parse(self.line.replace("0:3000:0:", bad, 1))
