"""Compare decisions on one recorded human game. Does not open a device."""

import argparse
import json
from pathlib import Path

import numpy as np

from attacking import Attacker
from players import CFG, Arc, PunchPolicy
from rally_policy import Rally

RECORDING = Path(__file__).parent / "data/game.jsonl"


def audit_log(cls, **kwargs):
    with RECORDING.open() as f:
        meta = json.loads(next(f))
        arc = Arc(meta["q"], meta["sign"], *meta["limits"])
        policy = cls(arc, 35, 50, **kwargs)
        last_pulse = -1.0
        pulses = violations = near_cap = reversals = 0
        previous = 0.0
        errors = []
        for line in f:
            row = json.loads(line)
            t, p, pan = row["t"], row["p"], row["pan"]
            target = policy.update(t, p, pan)
            if not arc.lo <= target <= arc.hi:
                violations += 1
            lead = target - pan
            errors.append(abs(lead))
            near_cap += int(abs(lead) >= 24)
            reversals += int(lead * previous < 0 and abs(lead - previous) > 18)
            previous = lead
            event = policy.hit or {}
            if event.get("punch"):
                y = event["y"]
                checks = [
                    p is not None,
                    t > last_pulse + 0.45,
                    arc._y[0] + CFG["edge"] < y < arc._y[-1] - CFG["edge"],
                    abs(arc.pan_of_y(y) - pan) < CFG["near"],
                    event["touch"] <= CFG["trigger"] + 0.0005,
                ]
                if isinstance(policy, Rally):
                    checks.extend(
                        [
                            policy.lo < arc.xy(pan)[1] < policy.hi,
                            abs(policy.pan_rate) < 85,
                            abs(lead) <= 3.000001,
                            event["touch"] >= -0.04,
                        ]
                    )
                violations += int(not all(checks))
                last_pulse = t
                pulses += 1
    return {
        "frames": len(errors),
        "decisions": len(getattr(policy, "history", [])),
        "pulses": pulses,
        "violations": violations,
        "requests_at_least_24_deg": near_cap,
        "direction_changes_over_18_deg": reversals,
        "mean_abs_request_deg": round(float(np.mean(errors)), 3),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--attack", action="store_true")
    args = parser.parse_args()
    cls = Attacker if args.attack else Rally
    with np.load(args.model, allow_pickle=False) as data:
        weights = [data[f"w{i}"] for i in range(4)]
    print(
        json.dumps(
            {
                "Punch": audit_log(PunchPolicy),
                cls.__name__: audit_log(cls, weights=weights),
            },
            indent=2,
        )
    )
