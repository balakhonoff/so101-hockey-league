"""Development only. Separate the effects of learned play and extra planning."""

import argparse
import math
import multiprocessing as mp
from collections import Counter
from pathlib import Path

from duel_report import read_schedule
from league import ARC, PLAYERS, play
from ricochet import Ricochet, solver
from ricochet_eval import RUNS, match
from selfplay import Audit, collect

RIVALS = ("PlannerPro", "Punch")
FIRST, COUNT = 220000, 600


def fixed(job):
    bot = Ricochet(ARC, 35, 50, fixed=3)
    ref = Audit()
    row = play(job, registry=dict(PLAYERS, Agent=lambda *args: bot), audit=ref)
    return (*row, ref.peak, bot.pulses), []


def analysis(folder):
    cells = [
        read_schedule(RUNS / "fixed/test.csv", FIRST, COUNT, RIVALS),
        read_schedule(RUNS / "attack/test.csv", FIRST, COUNT, tuple(PLAYERS)),
        read_schedule(folder / "fixed.csv", FIRST, COUNT, RIVALS),
        read_schedule(folder / "learned.csv", FIRST, COUNT, RIVALS),
    ]
    lines = [
        "# Do the weights still matter with lookahead?",
        "",
        "These are exploratory comparisons on the original Attack development starts 220000–220599. Each cell gives wins and losses against the same opponent. Both seats must be valid under all four configurations, so the counts differ from a standalone duel. A higher net score is better. No results here enter the primary test.",
        "",
        "Fixed play always selects the direct block, permits the guarded pulse and uses a long run-up. Learned play uses the same frozen Attack weights in both columns. Planning enables both the short-horizon search and the wider return cover.",
        "",
        "| Rival | Speed | Starts | Fixed | Learned | Fixed + planning | Learned + planning | Net change from enabling learning with planning |",
        "|:---|:---|---:|---:|---:|---:|---:|---:|",
    ]
    for limit, label in [(math.inf, "All"), (3.0, "Up to 3 m/s")]:
        for name in RIVALS:
            counts = [Counter() for _ in cells]
            for i in range(FIRST, FIRST + COUNT):
                pairs = [(c[i, "Agent", name], c[i, name, "Agent"]) for c in cells]
                if any(
                    r["invalid"] or float(r["peak_mps"]) > limit
                    for p in pairs
                    for r in p
                ):
                    continue
                for counter, (a, b) in zip(counts, pairs, strict=True):
                    counter.update([int(a["score"]), -int(b["score"])])
            scores = " | ".join(f"{c[1]}–{c[-1]}" for c in counts)
            delta = (counts[3][1] - counts[3][-1]) - (counts[2][1] - counts[2][-1])
            lines.append(
                f"| {name} | {label} | {counts[0].total() // 2} | {scores} | {delta:+d} |"
            )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    if args.run:
        solver()
        jobs = [
            (i, l, r)
            for i in range(FIRST, FIRST + COUNT)
            for name in RIVALS
            for l, r in [("Agent", name), (name, "Agent")]
        ]
        args.folder.mkdir(parents=True, exist_ok=False)
        with mp.Pool(args.workers) as pool:
            for name, runner in [("learned", match), ("fixed", fixed)]:
                collect(pool, jobs, args.folder / (name + ".csv"), runner=runner)
        (args.folder / "README.md").write_text(analysis(args.folder))
    else:
        print(analysis(args.folder), end="")
