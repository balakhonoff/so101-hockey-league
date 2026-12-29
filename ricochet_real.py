"""Replay numeric observations from a real match. No camera or motor access."""

import json
from pathlib import Path

import numpy as np

from players import Arc
from ricochet import Ricochet

ROOT = Path(__file__).resolve().parent


def replay():
    with np.load(ROOT / "selfplay_runs/attack/net-3.npz", allow_pickle=False) as net:
        weights = [net[f"w{i}"] for i in range(4)]
    with (ROOT / "selfplay_runs/real/round.jsonl").open() as f:
        meta = json.loads(next(f))
        rows = [json.loads(line) for line in f]
    arc = Arc(meta["q"], meta["sign"], *meta["limits"])
    agent = Ricochet(arc, 35, 50, weights=weights)
    errors = []
    disagreements = 0
    for row in rows:
        target = agent.update(row["t"], row["p"], row["pan"])
        pulse = bool(agent.hit and agent.hit.get("punch"))
        # The live wrapper replaces the target with a hold on tracking loss.
        if row["visible"]:
            errors.append(abs(row["target"] - target))
        disagreements += (pulse and row["visible"]) != row["pulse"]
    t = np.array([r["t"] for r in rows])
    pan = np.array([r["pan"] for r in rows])
    stroke = np.array([r["stroke_fraction"] for r in rows])
    dt = np.diff(t)
    if not np.all(dt > 0):
        raise ValueError("Non-monotonic timestamps")
    return {
        "seconds": round(float(np.ptp(t)), 2),
        "frames": len(rows),
        "hz": round(float(1 / dt.mean()), 2),
        "puck_detections": sum(r["p"] is not None for r in rows),
        "pan_speed_p99_5_deg_s": round(float(np.percentile(abs(np.diff(pan) / dt), 99.5)), 2),
        "tracked_targets": len(errors),
        "max_target_error_deg": float(max(errors)),
        "searches": agent.searches,
        "accepted": agent.accepted,
        "request_mismatches": disagreements,
        "recorded_requests": sum(r["pulse"] for r in rows),
        "recorded_starts": int(np.count_nonzero(np.diff((stroke > 0).astype(int), prepend=0) == 1)),
        "recorded_full_commands": int(np.count_nonzero(np.diff((stroke >= 1).astype(int), prepend=0) == 1)),
    }


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
