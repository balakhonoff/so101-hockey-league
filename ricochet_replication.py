"""Independent fixed-length replication against the earlier Attack network only."""

import argparse
import json
import multiprocessing as mp
from pathlib import Path

import mujoco
import numpy as np

from duel_report import report
from ricochet import solver
from ricochet_eval import match, weights
from selfplay import collect

FIRST = 1000000
COUNT = 16000
NAMES = ["Attack"]


def run(folder, workers):
    solver()
    weights("Attack")
    folder.mkdir(parents=True, exist_ok=False)
    config = {
        "start": FIRST,
        "starts": COUNT,
        "opponents": NAMES,
        "agent": "Ricochet",
        "workers": workers,
        "numpy": np.__version__,
        "mujoco": mujoco.__version__,
    }
    (folder / "settings.json").write_text(json.dumps(config, indent=2) + "\n")
    path = folder / "test.csv"
    jobs = [
        (i, l, r)
        for i in range(FIRST, FIRST + COUNT)
        for l, r in [("Agent", "Attack"), ("Attack", "Agent")]
    ]
    with mp.Pool(workers) as pool:
        collect(pool, jobs, path, runner=match)
    (folder / "README.md").write_text(report(path, FIRST, COUNT, NAMES))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    run(args.folder, args.workers)
