"""Convert only complete, unique Cyberwave log rows into the league CSV format."""

import argparse
import csv
import re
from itertools import combinations
from pathlib import Path

from players import PLAYERS

MATCHES = [(l, r) for a, b in combinations(PLAYERS, 2) for l, r in [(a, b), (b, a)]]
HEADER = ["seed", "left", "right", "score", "ms", "punches", "invalid"]


def parse(line):
    prefix, index, values, elapsed = line.strip().split()
    if (
        prefix != "LEAGUE_ROW"
        or not index.isdigit()
        or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", elapsed)
    ):
        raise ValueError("Malformed row header")
    records = []
    for (left, right), entry in zip(MATCHES, values.split(","), strict=True):
        score, ms, hits, reason = entry.split(":")
        if (
            score not in ("-1", "0", "1")
            or not ms.isdigit()
            or not 1 <= int(ms) <= 3000
            or not hits.isdigit()
            or int(hits) > 7
            or (int(hits) and "Punch" not in (left, right))
            or reason not in ("", "exit", "lift", "physics")
            or (not reason and score == "0" and int(ms) != 3000)
        ):
            raise ValueError(f"Bad result at {index} {left} {right}")
        records.append(
            (int(index), left, right, int(score), int(ms), int(hits), reason)
        )
    return records


def decode(lines, start, stop):
    rows = {}
    for line in lines:
        entries = parse(line)
        seed = entries[0][0]
        if seed in rows:
            raise ValueError(f"Duplicate start {seed}")
        rows[seed] = entries
    if not start < stop or set(rows) != set(range(start, stop)):
        raise ValueError("Missing or unexpected start IDs")
    return [entry for i in range(start, stop) for entry in rows[i]]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--start", type=int, default=160)
    p.add_argument("--stop", type=int, default=960)
    args = p.parse_args()
    data = decode(args.log.read_text().splitlines(), args.start, args.stop)
    with args.output.open("x", newline="") as f:
        obs = csv.writer(f, lineterminator="\n")
        obs.writerow(HEADER)
        obs.writerows(data)
    print(f"{len(data):,} rallies written to {args.output}")


if __name__ == "__main__":
    main()
