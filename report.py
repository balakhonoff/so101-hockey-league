"""Validate the full paired schedule, compute rankings and exact matched tests."""

import argparse
import csv
import itertools
import math
from collections import Counter
from pathlib import Path

from players import PLAYERS
from scoreboard import Scoreboard


def sign_test(pos, neg):
    n = pos + neg
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(pos, neg) + 1)) / 2**n)


def analyze(path, starts, start=0):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    games = {(int(r["seed"]), r["left"], r["right"]): r for r in rows}
    if len(games) != len(rows) or len(rows) != starts * 42:
        raise ValueError("Incomplete or duplicate schedule")
    pairs = []
    rates = {p: [] for p in PLAYERS}
    alt = Counter()
    rejected = Counter()
    bad = Counter()
    shots = 0
    for a, b in itertools.combinations(PLAYERS, 2):
        results = Counter()
        signs = Counter()
        for i in range(start, start + starts):
            first, second = games[i, a, b], games[i, b, a]
            for r in (first, second):
                value = 0 if r["invalid"] else int(r["score"])
                alt[r["left"]] += 1 + value
                alt[r["right"]] += 1 - value
            if first["invalid"] or second["invalid"]:
                rejected.update([a, b])
                bad[first["invalid"] or second["invalid"]] += 1
                continue
            x, y = int(first["score"]), -int(second["score"])
            assert x in (-1, 0, 1) and y in (-1, 0, 1)
            shots += int(first["punches"]) + int(second["punches"])
            results.update([x, y])
            signs[(x + y > 0) - (x + y < 0)] += 1
        w, l, d = results[1], results[-1], results[0]
        for p, u, v in [(a, w, l), (b, l, w)]:
            rates[p].append((u + 0.5 * d) / (u + v + d))
        pairs.append(
            [a, b, w, l, d, signs[1], signs[-1], sign_test(signs[1], signs[-1])]
        )
    adjusted = 0
    for i, row in enumerate(sorted(pairs, key=lambda r: r[-1])):
        adjusted = max(adjusted, min(1, row[-1] * (len(pairs) - i)))
        row.append(adjusted)
    ranked = sorted(PLAYERS, key=lambda p: -sum(rates[p]))
    board = Scoreboard(pairs)
    lines = [
        "# SO-101 air hockey · Round robin",
        "",
        f"{len(rows):,} rallies scheduled · {len(rows) - 2 * bad.total():,} scored · {bad.total()} paired starts excluded ({dict(bad)}) · {shots} Punch commands applied in scored rallies.",
        "",
        board.markdown(),
        "",
        "## Scoring used in the original protocol",
        "",
        "The standings above use total wins minus losses. The original ranking gives each opponent equal weight, since physics exclusions can leave different numbers of valid rallies.",
        "",
        "| Rank | Player | Mean points (%) |",
        "|---:|:---|---:|",
    ]
    for rank, p in enumerate(ranked, 1):
        lines.append(f"| {rank} | {p} | {100 * sum(rates[p]) / 6:.3f} |")
    lines += [
        "",
        "Each opponent has equal weight. A win earns 1, a draw 0.5 and a loss 0. Ranking is descriptive.",
        "",
        "## All matchups",
        "",
        "W and L are from A’s perspective. Paired wins compare net goals across both side assignments. Tied pairs contribute to standings but drop out of the two-sided exact sign test. Holm correction covers all 21 tests.",
        "",
        "| A | B | W | L | D | Pairs A | Pairs B | Raw p | Holm p |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for a, b, w, l, d, u, v, p, h in pairs:
        lines.append(f"| {a} | {b} | {w} | {l} | {d} | {u} | {v} | {p:.4g} | {h:.4g} |")
    lines += [
        "",
        "## Sensitivity check",
        "",
        "Count only the flagged rally as a draw and retain its partner. Exclusions in the main ranking can depend on play style. This alternative is descriptive.",
        "",
        "| Player | Excluded pairs in main analysis | Alternative mean points (%) |",
        "|---|---:|---:|",
    ]
    for p in sorted(PLAYERS, key=lambda p: -alt[p]):
        lines.append(f"| {p} | {rejected[p]} | {100 * alt[p] / (24 * starts):.3f} |")
    return "\n".join(lines) + "\n", board


def report(path, starts, start=0):
    return analyze(path, starts, start)[0]


def rl_scores(root):
    from duel_report import read_schedule, standings

    rivals = [*PLAYERS, "Pilot", "Attack"]
    rows = read_schedule(root / "selfplay_runs/ricochet/test.csv", 700000, 2000, rivals)
    results = standings(rows, 700000, 2000, rivals, math.inf)
    return {name: (w, l, d) for name, w, l, d, *_ in results if name in PLAYERS}


def publish_cloud(root):
    """Rebuild the published scoreboards from the separate archived schedules."""
    path = root / "results/replication.csv"
    text, board = analyze(path, 800, 160)
    path.with_suffix(".md").write_text(text)
    rl = rl_scores(root)
    for name, table in [("README.md", board.markdown(rl)), ("index.html", board.html(rl))]:
        file = root / name
        before, rest = file.read_text().split("<!-- scoreboard -->")
        _, after = rest.split("<!-- /scoreboard -->")
        file.write_text(
            before + "<!-- scoreboard -->\n" + table + "\n<!-- /scoreboard -->" + after
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", nargs="?", default="games.csv")
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--starts", type=int, default=160)
    parser.add_argument(
        "--publish-cloud",
        action="store_true",
        help="Update the cloud report, README and website from results/replication.csv",
    )
    args = parser.parse_args()
    if args.publish_cloud:
        publish_cloud(Path(__file__).resolve().parent)
        raise SystemExit
    Path(args.csv).with_suffix(".md").write_text(
        report(args.csv, args.starts, args.start)
    )
