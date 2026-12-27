# Two SO-101s in Cyberwave

![Overhead view returned by the Cyberwave MuJoCo simulation](../media/cyberwave-faceoff.jpg)

| Red wrist | Blue wrist |
|---|---|
| ![Red wrist](../media/cyberwave-red-wrist.jpg) | ![Blue wrist](../media/cyberwave-blue-wrist.jpg) |

These are RGB frames from a simulation started in the two-arm editor environment. There is also a [second overview](../media/cyberwave-blue-overview.jpg). The 54-second film predates this environment.

## Two ways to use the project

1. **Inspect the setup.** Create an editable scene with two SO-101s, four cameras, two attached mallets, white camera brackets, a textured rink and a yellow puck. Start MuJoCo in the editor to inspect the setup. The initial pose is a faceoff. No policies move the editor twins automatically.
2. **Evaluate policies.** Run [Cyberwave online controllers](https://docs.cyberwave.com/feature-reference/online-controllers) in simulation mode. Each hosted Python worker builds its own complete two-arm MuJoCo model and evaluates consecutive starts. The attached editor twin provides a simulation session. The batch controller never writes to its controls. Opening the editor will not show thousands of rallies. The controller logs are the source of the results.

The editor and tournament share geometry. The editor export has a free puck, standard actuator settings and separate joint-state metadata. The league [MJCF](../scene/duel.xml) includes a ready keyframe, a planar puck, contact settings and fitted responses. Reloading an unmodified editor XML may give zero joint angles. For the benchmark always use the pinned league scene. After re-exporting the two-arm editor setup and applying the saved ready angles, the two mallet centers agreed within 0.001 mm and all camera transforms matched the league model. That check only covers geometry at the initial pose.

## Recreate the editor scene

Requires a Cyberwave account with permission to create resources and use both catalog assets. Follow the main [installation instructions](../README.md). Set `CYBERWAVE_API_KEY` in your shell through your secret manager. Never commit it. Obtain your workspace UUID in Cyberwave. The following command creates a **new private environment** each time.

```sh
python -m cloud.create_scene "$WORKSPACE_UUID" --create
```

The script reads [scene.json](scene.json), resolves the new parent IDs before attaching each camera and mallet, uploads the rink texture and creates 23 primitives. It prints the environment and twin IDs. Keep these local. No automatic cleanup runs if a catalog asset is unavailable or creation fails. Inspect the new scene before retrying. The manifest uses the exact transforms and catalog IDs from this build. The packaged creator was checked with a mock API, and the source environment was built with the same operations through MCP and REST.

Select the new scene and start **MuJoCo** with streams enabled and automatic controllers disabled. Use a dedicated simulation with no physical connection. Cloud sessions may consume credits. Confirm both arms are facing each other and check the four camera views. Stop the simulation after inspection.

## Run a hosted batch

Use a running, dedicated MuJoCo simulation. Set `ENV_ID` to its environment UUID and `RED` and `BLUE` to its two SO-101 twin UUIDs. Never use live devices. Start with a single ID (42 rallies).

```sh
python -m cloud.submit "$ENV_ID" "$RED" .local/cloud-test --submit --start 160 --stop 161
python -m cloud.decode .local/cloud-test/rows.log .local/test.csv --start 160 --stop 161
```

The script checks the simulation and twin, creates a private code policy, submits it with simulation mode and live confirmation disabled, then collects complete log rows. It asks Cyberwave to stop that controller on exit. **Stop the underlying simulation separately** in the editor to end billing. Policies remain in your private workspace. Confirm stopped status after any network fault. These operations use the [Cyberwave API](https://api.cyberwave.com/api/v1/openapi.json). The public launcher packages the REST flow used for the experiment.

For 800 new starts, split the range across separate controller instances. One worker processes all 42 rallies of a start so its two legs always stay together. Run the next commands in separate terminals at the same time, with a sufficiently long session. The stop index is exclusive. Deployment latency and available capacity vary.

```sh
python -m cloud.submit "$ENV_ID" "$RED" .local/first --submit --start 160 --stop 560
python -m cloud.submit "$ENV_ID" "$BLUE" .local/second --submit --start 560 --stop 960
```

After both have finished, stop the simulation. Combine only these two logs. Leave the smoke test out.

```sh
cat .local/first/rows.log .local/second/rows.log > .local/combined.log
python -m cloud.decode .local/combined.log .local/combined.csv
python report.py .local/combined.csv --start 160 --starts 800
```

If deployment times out before the first row, check the controller status and retry the same block in a fresh directory. After a partial run, retain every complete row and submit only the missing IDs. Append their rows before decoding. The decoder rejects incomplete schedules, repeated IDs and malformed fields. Never choose between repeat runs based on scores. A small smoke test can have zero valid pairs in a matchup, so use the full schedule for inference.

## What runs where

- The client builds source, uploads it, polls logs, validates the schedule and computes the report. The optional `python -m cloud.build .local/controller.py` lets you inspect the generated code without deploying it. Create .local first.
- The server loads the league XML and downloads the pinned v1 repository archive to obtain scene assets. Each asset is verified against its SHA-256 digest. The hosted runtime must support NumPy, MuJoCo, background execution and access to GitHub's archive endpoint.
- Each worker steps both arms and the puck, generates noisy observations, applies the frozen strategies and scores goals on the cloud host. No camera frames, hardware, hosted model inference or local simulation results feed the league. A single worker runs starts serially.
- Each `LEAGUE_ROW` has a seed, 42 comma-separated `score:ms:punches:invalid` records and cumulative worker seconds after model initialization. Pairs follow `itertools.combinations(PLAYERS, 2)`, forward then reversed. The final field resets in each worker. Do not sum cumulative times to estimate parallel wall time.

## How to audit this run

From a clean checkout with the base dependencies installed, run

```sh
python -m cloud.verify
mkdir -p .local
python -m cloud.decode results/cloud.log .local/audit.csv
python report.py .local/audit.csv --start 160 --starts 800
cmp .local/audit.md results/replication.md
```

The verifier regenerates the controller source for each requested range, checks digests against [the run manifest](../results/workers.json), enforces complete coverage, compares every CSV field to [the filtered controller output](../results/cloud.log) and recomputes the report. This is an integrity check within the repository. The text logs are not a third-party attestation. Session IDs let the workspace owner cross-reference Cyberwave history. No credentials are needed to audit the data.

Two hosted code controllers processed disjoint ranges concurrently after an initial serial phase. The first session used the original single-goalie environment. The second used the two-arm editor environment shown above. In both sessions the controller computed **both** players and physics in its own model. A third simultaneous deployment timed out three times before returning any rows. We split the rest between the two working sessions. Rebalancing depended only on throughput. No classification or score was used to decide which starts to retain.

| Start IDs (inclusive) | Host scene | Starts | Rallies |
|---|---|---:|---:|
| 160–399 | Original goalie | 240 | 10,080 |
| 400–679 | Two arms | 280 | 11,760 |
| 680–879 | Original goalie | 200 | 8,400 |
| 880–927 | Two arms | 48 | 2,016 |
| 928–959 | Original goalie | 32 | 1,344 |

The initial controller was sent IDs 160–959. We stopped it at the new partition boundary after 399. Its digest therefore corresponds to the original request. The manifest gives both requested and retained bounds as half-open intervals. The published launcher adds a unique log prefix to distinguish warm-host output from older runs. It strips that prefix before saving the same row format. The archived run used the source generated by [build.py](build.py) directly.

For a speed comparison and the effect of different machines, see [worker timings](../results/performance.md).
