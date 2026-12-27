"""Offline calibration exercises on two separate physical recordings."""

import csv

import mujoco as mj
import numpy as np

from fitting import fit_samples
from league import REF, ROOT, M


def fit_arc():
    """Fit u = c + R(sign * pan) v to paired camera and encoder samples."""
    _, pan, x, y = np.loadtxt(ROOT / "data/sweep.csv", delimiter=",", skiprows=1).T
    return fit_samples(pan, x, y)


def replay():
    """Isolate the response to pan targets. Puck at midfield, no forward pulse."""
    with open(ROOT / "data/pan.csv") as f:
        rows = list(csv.DictReader(f))
    d = mj.MjData(M)
    mj.mj_resetDataKeyframe(M, d, 0)
    goal = float(rows[0]["observed_deg"])
    d.ctrl[0] = d.qpos[0] = np.radians(goal)
    lead = 8
    now = 0
    queue = []
    for row in rows:
        end = round(1000 * (float(row["seconds"]) - float(rows[0]["seconds"])))
        while now < end:
            while queue and queue[0][0] <= now:
                _, goal, lead = queue.pop(0)
            pan = np.rad2deg(d.qpos[0])
            d.ctrl[0] = np.deg2rad(max(pan - lead, min(pan + lead, goal)))
            n = min(4, end - now, queue[0][0] - now if queue else 4)
            mj.mj_step(M, d, nstep=n)
            now += n
        yield row, d.qpos.copy()
        target = np.clip(float(row["target_deg"]), *REF["limits"])
        queue.append(
            (
                now + 44,
                target,
                24 if row["mode"] in ("shadow", "strike", "block", "ready") else 8,
            )
        )


def tracking():
    errors = []
    for row, q in replay():
        errors.append(
            np.array([float(row["baseline_deg"]), np.degrees(q[0])])
            - float(row["observed_deg"])
        )
    return np.sqrt(np.mean(np.square(errors), axis=0))


if __name__ == "__main__":
    err, sign, q, n = fit_arc()
    print(
        f"Sweep fit: {n} inliers, median error {err:.2f} rink units, sign {sign}, q {q.round(2)}"
    )
    before, after = tracking()
    print(f"Pan RMSE: {before:.2f} deg (recorded baseline), {after:.2f} deg (replay)")
