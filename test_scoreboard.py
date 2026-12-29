"""Check both views against the individual legs of the archived cloud run."""

import csv
import unittest
from collections import Counter
from pathlib import Path

from report import analyze, rl_scores

ROOT = Path(__file__).parent


class Scoreboards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = ROOT / "results/replication.csv"
        cls.text, cls.board = analyze(cls.path, 800, 160)

    def test_direction_and_totals(self):
        with self.path.open() as file:
            rows = list(csv.DictReader(file))

        def pairing(r):
            return r["seed"], frozenset((r["left"], r["right"]))

        excluded = {pairing(r) for r in rows if r["invalid"]}
        counts = Counter()
        for row in rows:
            if pairing(row) in excluded:
                continue
            a, b, score = row["left"], row["right"], int(row["score"])
            counts[a, b, score] += 1
            counts[b, a, -score] += 1
        self.assertEqual(len(self.board.scores), 42)
        for (p, opponent), result in self.board.scores.items():
            expected = tuple(counts[p, opponent, k] for k in (1, -1, 0))
            self.assertEqual(result, expected)
        self.assertEqual(self.board.scores["PlannerPro", "Punch"], (42, 25, 1209))
        self.assertEqual(self.board.scores["Punch", "PlannerPro"], (25, 42, 1209))
        self.assertEqual(
            [self.board.margin(p) for p in self.board.order],
            [405, 353, 340, 334, 331, -116, -1647],
        )
        self.assertEqual(
            sum(sum(line) for line in self.board.totals.values()), 27530 * 2
        )

    def test_published_views(self):
        self.assertEqual(self.text, self.path.with_suffix(".md").read_text())
        rl = rl_scores(ROOT)
        self.assertEqual(rl["PlannerPro"], (217, 87, 3182))
        self.assertEqual(rl["Punch"], (184, 86, 3094))
        order, scores = self.board.comparison(rl)
        self.assertEqual(len(order), 8)
        self.assertEqual(len(scores), 56)
        for name, (w, l, d) in rl.items():
            self.assertGreater(w, l)
            self.assertEqual(scores[name, "Ricochet RL"], (l, w, d))
        self.assertEqual(len(self.board.scores), 42)
        for path, table in [
            ("README.md", self.board.markdown(rl)),
            ("index.html", self.board.html(rl)),
        ]:
            fragment = (
                (ROOT / path)
                .read_text()
                .split("<!-- scoreboard -->")[1]
                .split("<!-- /scoreboard -->")[0]
            )
            self.assertEqual(table, fragment.strip())
