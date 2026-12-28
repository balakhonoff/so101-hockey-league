"""Retrospective multiplicity check. Never pool the two independent schedules."""

import argparse
import math
from pathlib import Path

from duel_report import read_schedule, standings
from ricochet_eval import OPPONENTS, START, STARTS
from ricochet_replication import COUNT, FIRST, NAMES


def joint(main, extra):
    tests = []
    for stage, path, first, n, names in (
        ("Initial", main, START, STARTS, OPPONENTS),
        ("Follow-up", extra, FIRST, COUNT, NAMES),
    ):
        data = read_schedule(path, first, n, names)
        for result in standings(data, first, n, names, math.inf):
            name, w, l, _, _, _, a, b, p, _ = result
            tests.append((p, stage, name, w, l, a, b))
    lines = [
        "# Retrospective Holm check",
        "",
        "These tests cover nine opponents in the first test and one additional independent evaluation of Attack. The follow-up was chosen after seeing the initial results. This table adjusts across all ten primary comparisons together as a sensitivity check. It neither pools the two Attack experiments nor changes the first test.",
        "",
        "| Schedule | Opponent | W–L | Positive vs negative starts | Raw p | Holm p across ten |",
        "|:---|:---|---:|---:|---:|---:|",
    ]
    adjusted = 0.0
    for i, (p, stage, name, w, l, a, b) in enumerate(sorted(tests)):
        adjusted = max(adjusted, min(1.0, (len(tests) - i) * p))
        lines.append(
            f"| {stage} | {name} | {w}–{l} | {a}–{b} | {p:.5g} | {adjusted:.5g} |"
        )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("initial", type=Path)
    parser.add_argument("extra", type=Path)
    args = parser.parse_args()
    print(joint(args.initial, args.extra), end="")
