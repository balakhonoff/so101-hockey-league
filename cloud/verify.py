"""Audit the recorded controller builds, serve IDs, raw rows, CSV and report offline."""

import csv
import hashlib
import json
from pathlib import Path

from cloud.build import source
from cloud.decode import HEADER, decode
from report import report


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify(root):
    workers = json.loads((root / "workers.json").read_text())
    payload = (root / "cloud.log").read_bytes()
    check(hashlib.sha256(payload).hexdigest() == workers["log_sha256"], "Log checksum")
    lines = payload.decode("ascii").splitlines()
    games = decode(lines, 160, 960)
    times = {int(line.split()[1]): float(line.split()[-1]) for line in lines}
    seen = set()
    for row in workers["runs"]:
        start, stop = row["requested"]
        code = source(start, stop)
        check(
            hashlib.sha256(code.encode()).hexdigest() == row["source_sha256"],
            "Controller digest",
        )
        a, b = row["retained"]
        check(start <= a < b <= stop, "Worker span")
        indices = range(a, b)
        check(not seen.intersection(indices), "Duplicate worker coverage")
        check(all(0 < times[i] < times[i + 1] for i in range(a, b - 1)), "Worker clock")
        check(times[b - 1] == row["elapsed_s"], "End time")
        seen.update(indices)
    check(seen == set(times), "Missing worker coverage")
    path = root / "replication.csv"
    with path.open() as f:
        rows = csv.reader(f)
        check(next(rows) == HEADER, "CSV header")
        for record, expected in zip(rows, games, strict=True):
            check(record == list(map(str, expected)), "Row mismatch")
    check(
        path.with_suffix(".md").read_text() == report(path, 800, 160),
        "Standings mismatch",
    )
    print(f"Verified {len(seen)} starts, {len(games):,} rallies and 21 matchups.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parents[1] / "results")
