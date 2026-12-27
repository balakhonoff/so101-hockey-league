"""Run the Punch controller against recorded, rounded physical observations."""

import json
from pathlib import Path

import numpy as np
from players import Arc, PunchPolicy


def evaluate():
    path = Path(__file__).parent / "data/game.jsonl"
    with path.open() as frames:
        meta = json.loads(next(frames))
        player = PunchPolicy(Arc(meta["q"], meta["sign"], *meta["limits"]), 35, 50)
        errors = []
        recorded = set()
        predicted = set()
        for i, line in enumerate(frames):
            r = json.loads(line)
            target = player.update(r["t"], r["p"], r["pan"])
            errors.append(abs(target - r["target"]))
            if (player.hit or {}).get("punch"):
                predicted.add(i)
            if r["punch"]:
                recorded.add(i)
    return errors, recorded, predicted


if __name__ == "__main__":
    errors, recorded, predicted = evaluate()
    print(
        f"{len(errors)} frames, median absolute target error {np.median(errors):.3f} deg"
    )
    print(
        f"Punch triggers: {len(recorded)} recorded, {len(predicted)} replayed, {len(recorded & predicted)} on identical frames"
    )
