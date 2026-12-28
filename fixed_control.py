"""Ablate the network without changing the second policy's action limits."""

import argparse
import json
import multiprocessing as mp
from pathlib import Path

import mujoco
import numpy as np

from attacking import Attacker, Pressure
from league import ARC, PLAYERS, play
from selfplay import collect


def fixed(job):
    # Fixed option 3: direct block, pulse permitted, long run-up.
    b = Attacker(ARC, 35, 50, fixed=3)
    ref = Pressure()
    row = play(job, registry=dict(PLAYERS, Agent=lambda *a: b), audit=ref)
    return (*row, ref.peak, b.pulses), []


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--workers", type=int, default=2)
    opts = p.parse_args()
    folder = opts.out
    names = ["PlannerPro", "Punch"]
    folder.mkdir(exist_ok=False, parents=True)
    settings = {
        "start": 220000,
        "starts": 600,
        "opponents": names,
        "fixed": 3,
        "numpy": np.__version__,
        "mujoco": mujoco.__version__,
    }
    (folder / "settings.json").write_text(json.dumps(settings, indent=2))
    jobs = [
        (i, l, r)
        for i in range(220000, 220600)
        for op in names
        for l, r in [("Agent", op), (op, "Agent")]
    ]
    with mp.Pool(opts.workers) as pool:
        collect(pool, jobs, folder / "test.csv", runner=fixed)
