"""Compare learned and fixed decisions on the same held-out paired starts."""

import argparse
import math
from collections import Counter
from pathlib import Path

from duel_report import read_schedule
from players import PLAYERS
from report import sign_test


def compare(attack, fixed):
    rivals = ("PlannerPro", "Punch")
    a = read_schedule(attack, 220000, 600, tuple(PLAYERS))
    b = read_schedule(fixed, 220000, 600, rivals)
    lines = [
        "# What changes when the network chooses?",
        "",
        "Use the same side-swapped starts, movement limits, available plays and physics in both runs. The control always picks the direct block with a guarded pulse and the long lateral run-up. Compare only starts with all four rallies valid. Positive differences favour the network. Each paired start contributes one sign, with ties ignored in the exact two-sided test. These comparisons are exploratory.",
        "",
        "| Opponent | Filter | Common starts | Learned W–L | Fixed W–L | Difference in margins | Better–worse starts | Raw p |",
        "|:---|:---|---:|---:|---:|---:|---:|---:|",
    ]
    for lim in (math.inf, 3.0):
        for name in rivals:
            learned, control, signs = Counter(), Counter(), Counter()
            for seed in range(220000, 220600):
                group = [
                    g[seed, l, r]
                    for g in (a, b)
                    for l, r in [("Agent", name), (name, "Agent")]
                ]
                if any(x["invalid"] or float(x["peak_mps"]) > lim for x in group):
                    continue
                w, x, y, z = [
                    int(s["score"]) * (1 if s["left"] == "Agent" else -1) for s in group
                ]
                learned.update([w, x])
                control.update([y, z])
                d = w + x - y - z
                signs[(d > 0) - (d < 0)] += 1
            delta = learned[1] - learned[-1] - control[1] + control[-1]
            label = "League" if math.isinf(lim) else "At most 3 m/s"
            p = sign_test(signs[1], signs[-1])
            lines.append(
                f"| {name} | {label} | {signs.total()} | {learned[1]}–{learned[-1]} | {control[1]}–{control[-1]} | {delta:+d} | {signs[1]}–{signs[-1]} | {p:.4g} |"
            )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("learned", type=Path)
    p.add_argument("control", type=Path)
    args = p.parse_args()
    print(compare(args.learned, args.control), end="")
