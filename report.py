"""Validate the full paired schedule, compute rankings and exact matched tests."""

import argparse, csv, itertools, math
from collections import Counter
from pathlib import Path
from players import PLAYERS


def sign_test(pos, neg):
    n = pos + neg
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(pos, neg) + 1)) / 2**n)


def report(path, starts, start=0):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    games = {(int(r["seed"]), r["left"], r["right"]): r for r in rows}
    if len(games) != len(rows) or len(rows) != starts * 42:
        raise ValueError("Incomplete or duplicate schedule")
    pairs = []
    stats = {p: Counter() for p in PLAYERS}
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
            stats[p].update(w=u, l=v, d=d)
            rates[p].append((u + 0.5 * d) / (u + v + d))
        pairs.append(
            [a, b, w, l, d, signs[1], signs[-1], sign_test(signs[1], signs[-1])]
        )
    adjusted = 0
    for i, row in enumerate(sorted(pairs, key=lambda r: r[-1])):
        adjusted = max(adjusted, min(1, row[-1] * (len(pairs) - i)))
        row.append(adjusted)
    ranked = sorted(PLAYERS, key=lambda p: -sum(rates[p]))
    lines = [
        "# SO-101 air hockey · Round robin",
        "",
        f"{len(rows):,} rallies scheduled · {len(rows) - 2 * bad.total():,} scored · {bad.total()} paired starts excluded ({dict(bad)}) · {shots} Punch commands applied in scored rallies.",
        "",
        "| Rank | Player | Wins | Losses | Draws | Mean points (%) |",
        "|---:|:---|---:|---:|---:|---:|",
    ]
    for rank, p in enumerate(ranked, 1):
        c = stats[p]
        lines.append(
            f"| {rank} | {p} | {c['w']} | {c['l']} | {c['d']} | {100 * sum(rates[p]) / 6:.3f} |"
        )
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
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", nargs="?", default="games.csv")
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--starts", type=int, default=160)
    args = parser.parse_args()
    Path(args.csv).with_suffix(".md").write_text(report(args.csv, args.starts, args.start))
