"""Locate the first >3 m/s sample in scored losses against the five top opponents."""

import argparse
import csv
import math
from collections import Counter
from pathlib import Path

from attacking import Attacker
from league import ARC, BATS, PLAYERS, play
from selfplay import load


def losses(folder):
    weights = load(folder / "net-3.npz")
    with (folder / "test.csv").open() as f:
        rows = list(csv.DictReader(f))
    bad = {
        (r["seed"], r["right"] if r["left"] == "Agent" else r["left"])
        for r in rows
        if r["invalid"]
    }
    for r in rows:
        s = 0 if r["left"] == "Agent" else 1
        opp = r["left"] if s else r["right"]
        if (
            opp in ("Static", "Follower")
            or (r["seed"], opp) in bad
            or int(r["score"]) != (1 if s else -1)
        ):
            continue
        first = []
        if float(r["peak_mps"]) > 3:

            def audit(t, d, first=first, s=s, opp=opp):
                if first or math.hypot(d.qvel[12], d.qvel[13]) <= 3.0:
                    return
                x, y = d.qpos[12:14]
                nearest = int(x > 0.24)
                bat = d.geom_xpos[BATS[nearest]]
                # Nominal puck radius 21 mm and bat radius 30 mm.
                first.extend(
                    [
                        t,
                        "Agent" if nearest == s else opp,
                        round(1000 * (0.144 - abs(y) - 0.021), 2),
                        round(1000 * (math.hypot(x - bat[0], y - bat[1]) - 0.051), 2),
                    ]
                )

            bot = Attacker(ARC, 35, 50, weights=weights)
            replay = play(
                (int(r["seed"]), r["left"], r["right"]),
                registry=dict(PLAYERS, Agent=lambda *args, b=bot: b),
                audit=audit,
            )
            if (
                list(map(str, replay))
                != [
                    r[k]
                    for k in (
                        "seed",
                        "left",
                        "right",
                        "score",
                        "ms",
                        "punches",
                        "invalid",
                    )
                ]
                or not first
            ):
                raise RuntimeError(f"Could not reproduce {r['seed']}")
        yield [opp, r["seed"], s, round(float(r["peak_mps"]), 3), *(first or [""] * 4)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    table = list(losses(args.folder))
    with (args.folder / "losses.csv").open("x") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "opponent",
                "seed",
                "agent_side",
                "peak_mps",
                "first_fast_ms",
                "nearest_end",
                "side_rail_gap_mm",
                "mallet_gap_mm",
            ]
        )
        writer.writerows(table)
    print(
        "Losses by opponent and end at first fast sample",
        Counter((r[0], r[5]) for r in table),
    )
    print(
        "Fast losses with both gaps at most 5 mm",
        Counter(r[0] for r in table if r[4] and max(r[6:]) <= 5),
    )
