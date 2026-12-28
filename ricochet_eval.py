"""Run the fixed independent Ricochet test on the unmodified league."""

import argparse
import json
import multiprocessing as mp
from functools import cache
from pathlib import Path

import mujoco
import numpy as np

from attacking import Attacker
from duel_report import report
from league import ARC, PLAYERS, play
from rally_policy import Rally
from ricochet import Ricochet, solver
from selfplay import Audit, collect, load

START = 700000
STARTS = 2000
RIVALS = {"Pilot": Rally, "Attack": Attacker}
OPPONENTS = [*PLAYERS, *RIVALS]
RUNS = Path(__file__).resolve().parent / "selfplay_runs"


@cache
def weights(name):
    return load(RUNS / name.lower() / "net-3.npz")


def player(name):
    if name == "Agent":
        return Ricochet(ARC, 35, 50, weights=weights("Attack"))
    if name in RIVALS:
        return RIVALS[name](ARC, 35, 50, weights=weights(name))
    return PLAYERS[name](ARC, 35, 50)


def match(job):
    _, left, right = job
    bots = {name: player(name) for name in (left, right)}
    registry = {name: (lambda *args, bot=bot: bot) for name, bot in bots.items()}
    audit = Audit()
    row = play(job, registry=registry, audit=audit)
    return (*row, audit.peak, bots["Agent"].pulses), []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("Specify a positive worker count")
    solver()
    for name in RIVALS:
        weights(name)
    args.out.mkdir(parents=True, exist_ok=False)
    config = {
        "start": START,
        "starts": STARTS,
        "opponents": OPPONENTS,
        "agent": "Ricochet",
        "workers": args.workers,
        "numpy": np.__version__,
        "mujoco": mujoco.__version__,
    }
    (args.out / "settings.json").write_text(json.dumps(config, indent=2) + "\n")
    schedule = [
        (i, l, r)
        for i in range(START, START + STARTS)
        for name in OPPONENTS
        for l, r in [("Agent", name), (name, "Agent")]
    ]
    path = args.out / "test.csv"
    with mp.Pool(args.workers) as pool:
        collect(pool, schedule, path, runner=match)
    (args.out / "README.md").write_text(report(path, START, STARTS, OPPONENTS))


if __name__ == "__main__":
    main()
