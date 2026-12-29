"""Describe paired effect sizes and decisions on recorded frames, entirely offline."""

import argparse
import json
import math
from pathlib import Path

import numpy as np

from attacking import Attacker
from duel_report import read_schedule, standings
from players import Arc, PunchPolicy
from ricochet import Ricochet
from ricochet_eval import OPPONENTS, START, STARTS, weights
from selfplay_replay import RECORDING, audit_log


def effect(scores, rng):
    """Percentile interval for goals per 100 rallies, resampling complete starts."""
    if not scores:
        raise ValueError("No valid starts")
    # Each start contributes two results. Resampling the histogram of pair
    # scores is equivalent to drawing that many whole starts with replacement.
    bins = np.arange(-2, 3)
    counts = np.bincount(np.asarray(scores) + 2, minlength=5)
    draws = rng.multinomial(len(scores), counts / len(scores), size=20000)
    values = (draws @ bins) * (50.0 / len(scores))
    return np.mean(scores) * 50, *np.quantile(values, [0.025, 0.975])


def summary(path):
    rows = read_schedule(path, START, STARTS, OPPONENTS)
    primary = standings(rows, START, STARTS, OPPONENTS, math.inf)
    rng = np.random.default_rng(710)
    passed = []
    lines = [
        "# Ricochet RL | Magnitude of the advantage",
        "",
        "A goal ends a rally. A timeout counts as a draw. Net goals per 100 valid rallies include draws in the denominator. The 95% intervals describe each opponent separately. They use 20,000 bootstrap resamples of whole valid starts, preserving both seats. Use the [adjusted tests](README.md) for the nine-opponent conclusion.",
        "",
        "The first seat receives the initial serve or starts near a stationary puck. The second seat defends the opposite end. Seat columns show wins minus losses. These splits are descriptive.",
        "",
        "| Opponent | Valid rallies | Draws | First seat | Second seat | Net per 100 | 95% interval | Pass |",
        "|:---|---:|---:|---:|---:|---:|---:|:---|",
    ]
    for name, w, l, d, bad, _, positive, negative, _, adjusted in primary:
        scores = []
        first = second = 0
        for i in range(START, START + STARTS):
            a, b = rows[i, "Agent", name], rows[i, name, "Agent"]
            if a["invalid"] or b["invalid"]:
                continue
            x, y = int(a["score"]), -int(b["score"])
            first += x
            second += y
            scores.append(x + y)
        if (
            first + second != w - l
            or 2 * len(scores) != w + l + d
            or len(scores) + bad != STARTS
        ):
            raise ValueError("Inconsistent schedule totals")
        net, low, high = effect(scores, rng)
        ok = w > l and positive > negative and adjusted < 0.05
        if ok:
            passed.append(name)
        lines.append(
            f"| {name} | {w + l + d:,} | {d / (w + l + d):.1%} | {first:+d} | {second:+d} | {net:+.2f} | {low:+.2f} to {high:+.2f} | {'Yes' if ok else 'No'} |"
        )
    lines += [
        "",
        f"{len(passed)} of {len(primary)} comparisons met the [frozen criterion](../../RICOCHET.md).",
        "",
    ]
    return "\n".join(lines)


def replay():
    with RECORDING.open() as file:
        meta = json.loads(next(file))
        arc = Arc(meta["q"], meta["sign"], *meta["limits"])
        network = weights("Attack")
        player = Ricochet(arc, 35, 50, weights=network)
        fixed = Ricochet(arc, 35, 50, fixed=3)
        changes = 0
        for line in file:
            frame = json.loads(line)
            inputs = frame["t"], frame["p"], frame["pan"]
            changes += int(abs(player.update(*inputs) - fixed.update(*inputs)) > 1)
    return {
        "Punch": audit_log(PunchPolicy),
        "Attack": audit_log(Attacker, weights=network),
        "Ricochet RL": audit_log(Ricochet, weights=network),
        "lookahead_calls": player.searches,
        "accepted_solutions": player.accepted,
        "frames_over_one_degree_from_fixed_play": changes,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", type=Path)
    args = parser.parse_args()
    if args.csv:
        print(summary(args.csv), end="")
    else:
        print(json.dumps(replay(), indent=2))
