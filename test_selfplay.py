"""No camera or arm access. Exercise guards and replay a physical observation log."""

import random
import tempfile
import unittest
from pathlib import Path

import numpy as np

from attacking import Attacker, Pressure
from duel_report import read_schedule, standings
from league import ARC, PLAYERS, play
from players import CFG
from rally_policy import ACTIONS, Rally
from selfplay import Audit, fit, load, rollout, save
from selfplay_replay import audit_log


class Tests(unittest.TestCase):
    def test_actions(self):
        self.assertEqual(len(ACTIONS), 12)
        self.assertEqual(CFG["stroke"], 15)
        for a, (_, allow) in enumerate(ACTIONS):
            for cls in (Rally, Attacker):
                result = audit_log(cls, fixed=a)
                self.assertEqual(result["frames"], 3578)
                self.assertGreater(result["decisions"], 0)
                self.assertEqual(result["violations"], 0)
                if not allow:
                    self.assertEqual(result["pulses"], 0)
                if a == 3:
                    self.assertGreater(result["pulses"], 0)

    def test_independence(self):
        for seed in (0, 24):
            job = (seed, "PlannerPro", "Punch")
            a = Audit()
            self.assertEqual(play(job), play(job, registry=dict(PLAYERS), audit=a))
            self.assertGreater(a.peak, 0)
        self.assertEqual(len(PLAYERS), 7)

    def test_seeded_selfplay(self):
        job = (12354, "Agent", "Snapshot", None, None, 1.0)
        a, b = rollout(job)
        c, d = rollout(job)
        self.assertEqual(a, c)
        np.testing.assert_array_equal(b, d)
        self.assertNotIn("Agent", PLAYERS)
        self.assertGreater(len(b), 0)
        self.assertEqual(len(b[0]), 15)

    def test_learning(self):
        rng = random.Random(257)
        rows = []
        for _ in range(2000):
            state = rng.choice([-1, 1])
            action = rng.randrange(12)
            reward = float(action == (1 if state > 0 else 6))
            rows.append([state] + [0] * 12 + [action, reward])
        weights = fit(np.asarray(rows), seed=7)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "weights.npz"
            save(path, weights)
            player = Rally(ARC, 35, 50, weights=load(path))
            self.assertEqual(player.select([1] + [0] * 12), 1)
            self.assertEqual(player.select([-1] + [0] * 12), 6)

    def test_pressure(self):
        ref = Pressure()
        ref.events = [(0.6, 1, 1.0)]
        self.assertGreater(ref.returns(0.2, 1, 0, 900, ""), 0)
        self.assertEqual(ref.returns(0.2, -1, 0, 900, ""), 0)
        self.assertLessEqual(ref.returns(0.2, 1, 1, 900, "exit"), 0)
        ref.peak = 4.0
        self.assertLessEqual(ref.returns(0.2, 1, 1, 900, ""), 0)

    def test_paired_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.csv"
            path.write_text(
                "seed,left,right,score,invalid,peak_mps\n1,Agent,Punch,1,,2.4\n1,Punch,Agent,-1,,4.1\n"
            )
            rows = read_schedule(path, 1, 1, ["Punch"])
            scores = standings(rows, 1, 1, ["Punch"], float("inf"))
            self.assertEqual(scores[0][1:8], [2, 0, 0, 0, 2, 1, 0])
            scores = standings(rows, 1, 1, ["Punch"], 3.0)
            self.assertEqual(scores[0][1:8], [0, 0, 0, 1, 1, 0, 0])
            with self.assertRaises(ValueError):
                read_schedule(path, 1, 2, ["Punch"])

    def test_checkpoints(self):
        for folder, cls in [("pilot", Rally), ("attack", Attacker)]:
            base = Path(__file__).parent / "selfplay_runs" / folder
            weights = load(base / "net-3.npz")
            audit = audit_log(cls, weights=weights)
            self.assertEqual(audit["violations"], 0)
            self.assertGreater(audit["pulses"], 0)
            self.assertEqual(audit["frames"], 3578)

    def test_bad_weights(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.npz"
            save(path, [np.array([np.nan])] * 4)
            with self.assertRaises(ValueError):
                load(path)
