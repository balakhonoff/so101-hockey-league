"""Local-only paired SO-101 round robin."""

import argparse, csv, itertools, json, math, multiprocessing, random
from collections import deque
from pathlib import Path
import mujoco as mj
import numpy as np
from players import PLAYERS, Arc, CFG

ROOT = Path(__file__).resolve().parent
SCENE = ROOT / "scene"
REF = json.loads((SCENE / "rink_180356.json").read_text())
ARC = Arc(REF["q"], 1, *REF["limits"])
M = mj.MjModel.from_xml_path(str(SCENE / "duel.xml"))
assert M.opt.timestep == 0.001 and M.nq == 15
BATS = [M.geom(s + "procedural__red_mallet__0_collision").id for s in ("", "away_")]
# 15 mm level line computed at the calibrated ready pose using hockey_punch_probe.line.
OFFSET = np.deg2rad([6.78726604, -7.77245189])
assert CFG["stroke"] == 15
START = 2026122700


def serve(i):
    r = random.Random(START + i)
    if i % 5 == 0:
        y = r.uniform(-0.085, 0.085)
        x = ARC.x_of_y(240 - y / 0.0006) * 0.0006 + r.uniform(0.025, 0.049)
        if math.hypot(x - 0.06388, y) < 0.053:
            x = 0.118
        return x, y, 0.0, 0.0
    y = r.uniform(-0.102, 0.102)
    vx = r.uniform(0.28, 1.12)
    vy = r.uniform(-0.72, 0.72)
    return 0.24, y, -vx, vy


def play(job, record=None, *, registry=None, audit=None):
    i, left, right = job
    rng = random.Random(START + 100000 + i)
    d = mj.MjData(M)
    mj.mj_resetDataKeyframe(M, d, 0)
    d.qpos[12:14], d.qvel[12:14] = serve(i)[:2], serve(i)[2:]
    registry = PLAYERS if registry is None else registry
    players = [registry[name](ARC, 35, 50) for name in (left, right)]
    pending = deque()
    hist = deque()
    commands = [(d.ctrl[k], 0.14) for k in (0, 6)]
    rest = d.ctrl[1:3].copy()
    extended = rest + OFFSET
    until = [0, 0]
    now = shots = outcome = 0
    invalid = ""
    for frame in range(90):
        if record is not None:
            record.append(d.qpos.copy())
        hist.append(
            (
                d.qpos[12] + rng.gauss(0, 0.0012),
                d.qpos[13] + rng.gauss(0, 0.0012),
                rng.random() < 0.035,
            )
        )
        if len(hist) > 2:
            x, y, lost = hist.popleft()
            for side, player in enumerate(players):
                p = (
                    None
                    if lost
                    else (
                        (800 - x / 0.0006, 240 + y / 0.0006)
                        if side
                        else (x / 0.0006, 240 - y / 0.0006)
                    )
                )
                target = player.update(now / 1000, p, math.degrees(d.qpos[6 * side]))
                lead = (
                    24 if player.mode in ("block", "shadow", "strike", "ready") else 8
                )
                punch = bool(player.hit and player.hit.get("punch"))
                pending.append(
                    (
                        now + 44,
                        side,
                        math.radians(max(ARC.lo, min(ARC.hi, target))),
                        math.radians(lead),
                        punch,
                    )
                )
        end = round((frame + 1) * 1000 / 30)
        while now < end:
            while pending and pending[0][0] <= now:
                _, side, angle, lead, punch = pending.popleft()
                commands[side] = (angle, lead)
                if punch:
                    shots += 1
                    until[side] = now + round(CFG["out"] * 1000)
            n = min(4, end - now, pending[0][0] - now if pending else 4)
            for side, (goal, lead) in enumerate(commands):
                k = side * 6
                a = d.qpos[k]
                d.ctrl[k] = max(a - lead, min(a + lead, goal))
                if until[side]:
                    if now >= until[side]:
                        until[side] = 0
                        d.ctrl[k + 1 : k + 3] = rest
                    else:
                        d.ctrl[k + 1 : k + 3] = extended
                        n = min(n, until[side] - now)
            mj.mj_step(M, d, nstep=n)
            now += n
            if audit is not None:
                audit(now, d)
            x, y = d.qpos[12:14]
            if d.geom_xpos[BATS[0], 2] > 0.917 or d.geom_xpos[BATS[1], 2] > 0.917:
                invalid = "lift"
            if x < 0 or x > 0.48:
                if abs(y) >= 0.09:
                    invalid = "exit"
                else:
                    outcome = 1 if x > 0.48 else -1
            if invalid or outcome:
                break
        if invalid or outcome:
            break
    if any(w.number for w in d.warning) or not np.isfinite(d.qpos).all():
        invalid = "physics"
    return i, left, right, outcome, now, shots, invalid


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--starts", type=int, default=160)
    parser.add_argument("--workers", type=int, default=7)
    parser.add_argument("--out", default="games.csv")
    args = parser.parse_args()
    if args.start < 0 or args.starts < 1 or args.workers < 1:
        parser.error("Require nonnegative start and positive starts and workers")
    jobs = [
        (i, l, r)
        for i in range(args.start, args.start + args.starts)
        for a, b in itertools.combinations(PLAYERS, 2)
        for l, r in [(a, b), (b, a)]
    ]
    with open(args.out, "x") as f, multiprocessing.Pool(args.workers) as pool:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["seed", "left", "right", "score", "ms", "punches", "invalid"])
        for k, row in enumerate(pool.imap(play, jobs, chunksize=3), 1):
            writer.writerow(row)
            if k % 420 == 0:
                f.flush()
                print(k, len(jobs), flush=True)


if __name__ == "__main__":
    main()
