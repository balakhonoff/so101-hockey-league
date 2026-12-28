"""Paired head-to-head results for a frozen learned controller."""

import argparse
import csv
import math
from collections import Counter
from pathlib import Path

from players import PLAYERS
from report import sign_test


def read_schedule(path, start, starts, opponents):
    rows = {}
    with path.open() as f:
        for r in csv.DictReader(f):
            key = (int(r["seed"]), r["left"], r["right"])
            if (
                key in rows
                or int(r["score"]) not in (-1, 0, 1)
                or not math.isfinite(float(r["peak_mps"]))
                or r["invalid"] not in ("", "lift", "exit", "physics")
            ):
                raise ValueError("Invalid row or duplicate")
            rows[key] = r
    expected = {
        (i, l, r)
        for i in range(start, start + starts)
        for p in opponents
        for l, r in [("Agent", p), (p, "Agent")]
    }
    if (
        set(rows) != expected
        or len(expected) != 2 * starts * len(opponents)
        or starts < 1
    ):
        raise ValueError("Missing or unexpected fixtures")
    return rows


def standings(rows, start, starts, opponents, limit):
    results = []
    for name in opponents:
        wins, signs = Counter(), Counter()
        alt = 0
        for i in range(start, start + starts):
            a, b = rows[i, "Agent", name], rows[i, name, "Agent"]

            def valid(r):
                return not r["invalid"] and float(r["peak_mps"]) <= limit

            alt += (int(a["score"]) if valid(a) else 0) - (
                int(b["score"]) if valid(b) else 0
            )
            if not valid(a) or not valid(b):
                continue
            x, y = int(a["score"]), -int(b["score"])
            wins.update([x, y])
            signs[(x + y > 0) - (x + y < 0)] += 1
        results.append(
            [
                name,
                wins[1],
                wins[-1],
                wins[0],
                starts - signs.total(),
                alt,
                signs[1],
                signs[-1],
                sign_test(signs[1], signs[-1]),
            ]
        )
    adj = 0.0
    for i, r in enumerate(sorted(results, key=lambda x: x[-1])):
        adj = max(adj, min(1.0, (len(results) - i) * r[-1]))
        r.append(adj)
    return results


def report(path, start, starts, opponents=tuple(PLAYERS)):
    rows = read_schedule(path, start, starts, opponents)
    lines = [
        "# Frozen agent vs league",
        "",
        f"{len(rows):,} local MuJoCo rallies. Start IDs {start} to {start + starts - 1}. Each opponent faced the agent twice per start, swapping sides.",
        f"The agent requested {sum(int(r['agent_punches']) for r in rows.values()):,} pulses across all rallies. These are requests, not confirmed hits.",
        "",
        "W, L and D count rallies from the agent’s perspective. Excluded pairs lose both legs. Alternate margin replaces each flagged leg with a draw. Paired wins compare the net score from both legs. Exact two-sided sign tests omit tied pairs. Holm adjustment spans all opponents in each table. The extra speed check is descriptive.",
    ]
    for limit, title in [
        (math.inf, "Original league checks"),
        (3.0, "Sensitivity check excluding peak puck speeds above 3 m/s"),
    ]:
        scores = standings(rows, start, starts, opponents, limit)
        lines += [
            "",
            "## " + title,
            "",
            "| Opponent | W | L | W−L | D | Excluded pairs | Alternate margin | Paired W–L | p | Holm p |",
            "|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for name, w, l, d, bad, alt, a, b, p, h in scores:
            lines.append(
                f"| {name} | {w} | {l} | {w - l:+d} | {d} | {bad} | {alt:+d} | {a}–{b} | {p:.4g} | {h:.4g} |"
            )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    p = parser.parse_args().path
    import json

    opts = json.loads(p.with_name("settings.json").read_text())
    print(report(p, opts["start"], opts["starts"], opts["opponents"]), end="")
