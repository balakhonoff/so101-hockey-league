"""No camera or arm access. Exercise guards and replay a physical observation log."""

import json
import random
import tempfile
import unittest
from pathlib import Path

import numpy as np

from league import ARC, PLAYERS, play
from players import CFG, Arc
from rally_policy import ACTIONS, Rally
from selfplay import Audit, fit, load, rollout, save


def replay_log(weights=None, fixed=None):
    with (Path(__file__).parent / "data/game.jsonl").open() as f:
        meta = json.loads(next(f))
        arc = Arc(meta["q"], meta["sign"], *meta["limits"])
        policy = Rally(arc, 35, 50, weights=weights, fixed=fixed)
        last = -1.0
        checks = []
        for l in f:
            row = json.loads(l)
            t, p, pan = row["t"], row["p"], row["pan"]
            target = policy.update(t, p, pan)
            checks.append(arc.lo <= target <= arc.hi)
            if (policy.hit or {}).get("punch"):
                y = policy.hit["y"]
                checks += [
                    p is not None,
                    t > last + 0.45,
                    arc._y[0] + CFG["edge"] < y < arc._y[-1] - CFG["edge"],
                    abs(arc.pan_of_y(y) - pan) < CFG["near"],
                    policy.lo < arc.xy(pan)[1] < policy.hi,
                    abs(policy.pan_rate) < 85,
                    abs(target - pan) <= 3.000001,
                ]
                last = t
        return len(policy.history), policy.pulses, all(checks)


class Tests(unittest.TestCase):
    def test_actions(self):
        self.assertEqual(len(ACTIONS), 12)
        self.assertEqual(CFG["stroke"], 15)
        for a, (_, allow) in enumerate(ACTIONS):
            decisions, pulses, valid = replay_log(fixed=a)
            self.assertGreater(decisions, 0)
            self.assertTrue(valid)
            if not allow:
                self.assertEqual(pulses, 0)
            if a == 3:
                self.assertGreater(pulses, 0)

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
