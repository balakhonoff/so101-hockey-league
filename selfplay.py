"""Monte Carlo control over guarded plays, entirely in local MuJoCo."""

import argparse
import csv
import json
import math
import multiprocessing as mp
import random
import time
from pathlib import Path

import mujoco
import numpy as np

from attacking import Attacker, Pressure
from league import ARC, PLAYERS, play
from rally_policy import ACTIONS, Rally


class Audit:
    def __init__(self):
        self.peak = 0.0
        self.side = 0

    def __call__(self, now, d):
        speed = math.hypot(d.qvel[12], d.qvel[13])
        if speed > self.peak:
            self.peak = speed
            self.side = 1 if d.qpos[12] < 0.24 else -1


def rollout(job):
    seed, left, right, weights, rival, epsilon, *options = job
    attack = bool(options and options[0])
    policy = Attacker if attack else Rally
    registry = PLAYERS.copy()
    bots = {}
    for side, name in ((1, left), (-1, right)):
        if name in ("Agent", "Snapshot"):
            bot = policy(
                ARC,
                35,
                50,
                weights=weights if name == "Agent" else rival,
                explore=epsilon if name == "Agent" or rival is None else 0.0,
                rng=random.Random(seed * 3 + side),
            )
            bots[side] = bot
            registry[name] = lambda *args, b=bot: b
    metrics = Pressure() if attack else Audit()
    row = play((seed, left, right), registry=registry, audit=metrics)
    _, _, _, score, ms, _, invalid = row
    subject = 1 if left == "Agent" else -1
    records = []
    if epsilon:
        for side, bot in bots.items():
            # MC returns from both seats. Do not reward solver explosions.
            r = score * side
            if invalid or metrics.peak > 3.0:
                r = -0.22 if metrics.side == side else 0.0
            for t, state, a in bot.history:
                value = (
                    metrics.returns(t, side, score * side, ms, invalid)
                    if attack
                    else r * math.exp(-0.32 * (ms / 1000.0 - t))
                )
                records.append([*state, a, value])
    return (*row, metrics.peak, bots[subject].pulses), records


def fit(samples, seed, epochs=18):
    """Fit action returns with a one-hidden-layer MLP and Adam."""
    rng = np.random.default_rng(seed)
    X, actions, y = samples[:, :-2], samples[:, -2].astype(int), samples[:, -1]
    hidden = 48
    params = [
        rng.normal(0, 0.35, (X.shape[1], hidden)),
        np.zeros(hidden),
        rng.normal(0, 0.01, (hidden, len(ACTIONS))),
        np.zeros(len(ACTIONS)),
    ]
    m, v = [np.zeros_like(p) for p in params], [np.zeros_like(p) for p in params]
    step = 0
    for epoch in range(epochs):
        order = rng.permutation(len(X))
        for begin in range(0, len(X), 256):
            ids = order[begin : begin + 256]
            x = X[ids]
            w, b, u, c = params
            h = np.tanh(np.dot(x, w) + b)
            pred = np.dot(h, u) + c
            ij = np.arange(len(ids)), actions[ids]
            err = np.zeros_like(pred)
            err[ij] = (pred[ij] - y[ids]) / len(ids)
            dh = (np.dot(err, u.T)) * (1 - h * h)
            step += 1
            lr = (
                0.003
                * (1 - 0.85 * epoch / epochs)
                * math.sqrt(1 - 0.999**step)
                / (1 - 0.9**step)
            )
            for j, g in enumerate(
                [np.dot(x.T, dh), dh.sum(0), np.dot(h.T, err), err.sum(0)]
            ):
                m[j] = 0.9 * m[j] + 0.1 * g
                v[j] = 0.999 * v[j] + 0.001 * g * g
                params[j] -= lr * m[j] / (np.sqrt(v[j]) + 1e-8)
    if not all(np.isfinite(v).all() for v in params):
        raise ArithmeticError("Non-finite weights")
    return params


def save(path, weights):
    np.savez(path, **{f"w{i}": v for i, v in enumerate(weights)})


def load(path):
    with np.load(path, allow_pickle=False) as data:
        weights = [data[f"w{i}"] for i in range(4)]
    shapes = [(13, 48), (48,), (48, len(ACTIONS)), (len(ACTIONS),)]
    if any(
        p.shape != shape or not np.isfinite(p).all()
        for p, shape in zip(weights, shapes, strict=True)
    ):
        raise ValueError("Invalid self-play checkpoint")
    return weights


HEADER = [
    "seed",
    "left",
    "right",
    "score",
    "ms",
    "punches",
    "invalid",
    "peak_mps",
    "agent_punches",
]


def collect(pool, jobs, path, runner=rollout):
    t0 = time.monotonic()
    records = []
    with path.open("x") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(HEADER)
        for i, (row, batch) in enumerate(pool.imap(runner, jobs, chunksize=5), 1):
            writer.writerow(row)
            records.extend(batch)
            if i % 500 == 0 or i == len(jobs):
                f.flush()
                print(
                    path.name,
                    i,
                    "/",
                    len(jobs),
                    f"{i / (time.monotonic() - t0):.1f} rallies/s",
                    flush=True,
                )
    return records


def train(pool, out, rounds, count, attack=False):
    if count % 10 or count < 100 or rounds * count > 80000:
        raise ValueError("Use multiples of 10 and at most 80k training games")
    replay, snapshots = [], []
    for k in range(rounds):
        epsilon = 1.0 if k == 0 else max(0.20, 0.66**k)
        rng = random.Random(733 + k)
        jobs = []
        first = 100000 if attack else 10000
        for i in range(first + k * count, first + (k + 1) * count):
            opponent = (
                "Snapshot"
                if rng.random() < 0.5
                else rng.choice(
                    ["Predictor", "Striker", "Sniper", "PlannerPro", "Punch"]
                )
            )
            pair = ["Agent", opponent]
            rng.shuffle(pair)
            rival = rng.choice(snapshots) if snapshots else None
            jobs.append(
                (i, *pair, snapshots[-1] if snapshots else None, rival, epsilon, attack)
            )
        records = collect(pool, jobs, out / f"train-{k}.csv")
        np.save(out / f"traces-{k}.npy", np.asarray(records))
        replay.extend(records)
        weights = fit(np.asarray(replay), k + 237)
        save(out / f"net-{k}.npz", weights)
        snapshots.append(weights)
        print(k, epsilon, len(replay), "decisions", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--workers", type=int, default=7)
    p.add_argument("--rounds", type=int, default=4)
    p.add_argument("--games", type=int, default=3000)
    p.add_argument("--attack", action="store_true")
    p.add_argument("--evaluate", type=Path)
    p.add_argument("--start", type=int, default=200000)
    p.add_argument("--starts", type=int, default=800)
    p.add_argument(
        "--opponents", nargs="+", choices=tuple(PLAYERS), default=list(PLAYERS)
    )
    args = p.parse_args()
    if args.evaluate and (args.start < 200000 or args.starts < 1):
        p.error("Use fresh test starts from 200000 onward")
    if (
        args.workers < 1
        or args.rounds < 1
        or len(set(args.opponents)) != len(args.opponents)
    ):
        p.error("Use positive worker and round counts and unique opponents")
    if args.evaluate:
        settings = args.evaluate.with_name("settings.json")
        if (
            settings.exists()
            and json.loads(settings.read_text()).get("attack", False) != args.attack
        ):
            p.error("Wrong action set for this checkpoint. Check the --attack flag.")
        w = load(args.evaluate)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "settings.json").write_text(
        json.dumps(
            dict(vars(args), numpy=np.__version__, mujoco=mujoco.__version__),
            default=str,
            indent=2,
        )
    )
    with mp.Pool(args.workers) as pool:
        if not args.evaluate:
            train(pool, args.out, args.rounds, args.games, args.attack)
        else:
            jobs = [
                (i, l, r, w, None, 0.0, args.attack)
                for i in range(args.start, args.start + args.starts)
                for op in args.opponents
                for l, r in [("Agent", op), (op, "Agent")]
            ]
            collect(pool, jobs, args.out / "test.csv")


if __name__ == "__main__":
    main()
