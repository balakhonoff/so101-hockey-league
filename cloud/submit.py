"""Deploy a private league policy to an existing dedicated Cyberwave MuJoCo simulation."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import time
import urllib.request
from uuid import UUID
from cloud.build import source
from cloud.decode import parse


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def api(route, body=None):
    req = urllib.request.Request(
        "https://api.cyberwave.com/api/v1/" + route,
        data=None if body is None else json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + os.environ["CYBERWAVE_API_KEY"],
            "Content-Type": "application/json",
        },
    )
    with urllib.request.build_opener(NoRedirect).open(req, timeout=75) as response:
        return json.loads(response.read() or b"{}")


def collect(folder, base, policy, start, stop, sid):
    seen = {}
    session = None
    deadline = time.monotonic() + 180
    while len(seen) < stop - start:
        sessions = api(base + "/online-controllers")
        row = next((x for x in sessions if x["controller_policy_uuid"] == policy), None)
        if not row:
            if session or time.monotonic() > deadline:
                raise RuntimeError("Session unavailable")
        else:
            if row["phase"] == "failed":
                raise RuntimeError("Controller failed")
            session = str(UUID(row["uuid"]))
            content = (
                api(f"{base}/online-controllers/{session}/logs?limit=1600").get(
                    "content"
                )
                or ""
            )
            for line in content.splitlines():
                if line.startswith("LEAGUE_ERROR"):
                    raise RuntimeError("Inspect the controller logs")
                if not line.startswith("LEAGUE_ROW "):
                    continue
                entries = parse(line)
                i = entries[0][0]
                if not start <= i < stop:
                    continue
                if i in seen:
                    if line != seen[i]:
                        raise RuntimeError("Ambiguous replay in session logs")
                    continue
                seen[i] = line
                with (folder / "rows.log").open("a") as f:
                    print(line, file=f)
                print(f"Start {i} saved ({len(seen)}/{stop - start})", flush=True)
                deadline = time.monotonic() + 180
        if len(seen) == stop - start:
            break
        if time.monotonic() > deadline:
            raise TimeoutError("No new starts in 180 seconds")
        if not any(
            x["simulation_id"] == sid and x["status"] == "running"
            for x in api(base + "/simulations")["active_simulations"]
        ):
            raise RuntimeError("Simulation stopped")
        time.sleep(10)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("environment", type=UUID)
    p.add_argument("twin", type=UUID)
    p.add_argument("directory", type=Path)
    p.add_argument("--start", type=int, default=160)
    p.add_argument("--stop", type=int, default=161)
    p.add_argument(
        "--submit",
        action="store_true",
        required=True,
        help="Create a private code policy and use cloud compute",
    )
    a = p.parse_args()
    base = "environments/" + str(a.environment)
    code = source(a.start, a.stop)
    if api("twins/" + str(a.twin))["environment_uuid"] != str(a.environment):
        raise ValueError("Twin is outside the specified environment")
    active = api(base + "/simulations")["active_simulations"]
    if (
        len(active) != 1
        or active[0]["status"] != "running"
        or active[0]["backend"] != "mujoco"
        or not active[0]["simulation_ready"]
    ):
        raise ValueError("Start one dedicated MuJoCo simulation first")
    if any(
        r["twin_uuid"] == str(a.twin)
        and r["phase"] not in ("stopped", "failed", "completed")
        for r in api(base + "/online-controllers")
    ):
        raise ValueError("Twin already has a controller")
    sid = active[0]["simulation_id"]
    a.directory.mkdir(parents=True, exist_ok=False)
    policy = str(
        UUID(
            api(
                "controller-policies",
                dict(
                    name=f"Air hockey {a.start} to {a.stop - 1}",
                    workspace_uuid=api(base)["workspace_uuid"],
                    visibility="private",
                    controller_type="code",
                    metadata=dict(code=code, control_rate_hz=30),
                ),
            )["uuid"]
        )
    )
    path = "controller-policies/" + policy
    (a.directory / "run.json").write_text(
        json.dumps(
            dict(
                simulation=sid,
                policy=policy,
                start=a.start,
                stop=a.stop,
                sha256=hashlib.sha256(code.encode()).hexdigest(),
            ),
            indent=2,
        )
    )
    try:
        api(
            path + "/execute",
            dict(
                twin_uuid=str(a.twin),
                mode="simulation",
                runtime_kind="simulation",
                simulation_backend="mujoco",
                confirm_live=False,
            ),
        )
        collect(a.directory, base, policy, a.start, a.stop, sid)
    finally:
        print(
            "Stopping league controller. Stop your simulation separately to end billing."
        )
        api(path + "/stop", dict(twin_uuid=str(a.twin)))


if __name__ == "__main__":
    main()
