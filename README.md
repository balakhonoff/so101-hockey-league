# SO-101 Air Hockey League

[![Watch the 54-second SO-101 demo](media/cover.jpg)](https://balakhonoff.github.io/so101-hockey-league/)

**[Watch the demo](https://balakhonoff.github.io/so101-hockey-league/)** · [HD download](https://github.com/balakhonoff/so101-hockey-league/releases/download/v1.0.0/so101-air-hockey.mp4) · [v1 film results](games.md) · [v2 cloud results](results/README.md)

One SO-101 plays air hockey against a human. To compare strategies without asking a person to repeat the same shot thousands of times, I mirrored the arm in simulation and gave seven controllers identical starts.

## Ricochet RL · from self-play to my table

I trained a small network in 16,000 simulated rallies, added a planner for bank shots and played against it on my SO-101. **The defense felt smarter than my old bot.** The little forward jab only fired twice in 151 seconds, so most of the game came down to positioning.

Ricochet RL beat all seven scripted opponents in a separate 36,000-rally local MuJoCo study using the Cyberwave scene. The same weights then ran on the real arm. You can replay every decision from my game without a robot.

**[Replay the real game](selfplay_runs/real/README.md)** · [Watch four simulated rallies](https://balakhonoff.github.io/so101-hockey-league/#ricochet) · [Head-to-head table](#head-to-head) · [Full RL study](RICOCHET.md) · [Train the network](SELFPLAY.md)

## v2 · 33,600 rallies on Cyberwave

**PlannerPro had the largest margin, with 553 wins and 148 losses (+405).** It finished ahead of all six opponents. Punch came second at +353, with most of its wins against Static and Follower.

<!-- scoreboard -->
## Wins minus losses

| Strategy | What it does | Wins | Losses | Difference | Draws |
|:---|:---|---:|---:|---:|---:|
| PlannerPro | Accounts for motor lag and covers the next shot | 553 | 148 | **+405** | 7,047 |
| Punch | Adds a 15 mm forward strike near contact | 543 | 190 | **+353** | 7,165 |
| Sniper | Angles the rebound toward a corner | 500 | 160 | **+340** | 7,320 |
| Predictor | Predicts the intercept, including bounces | 476 | 142 | **+334** | 7,448 |
| Striker | Winds up and sweeps at slow pucks | 497 | 166 | **+331** | 7,335 |
| Follower | Follows the puck's current position | 451 | 567 | **-116** | 5,856 |
| Static | Holds the center of the goal | 100 | 1,747 | **-1,647** | 6,649 |

## Ricochet RL vs the seven league players

Each row counts wins and losses for **Ricochet RL** in local MuJoCo. The cloud standings above use a separate schedule.

| Opponent | Wins | Losses | Difference | Draws |
|:---|---:|---:|---:|---:|
| PlannerPro | 217 | 87 | **+130** | 3,182 |
| Punch | 184 | 86 | **+98** | 3,094 |
| Sniper | 146 | 79 | **+67** | 3,245 |
| Predictor | 129 | 73 | **+56** | 3,294 |
| Striker | 129 | 76 | **+53** | 3,273 |
| Follower | 498 | 98 | **+400** | 1,978 |
| Static | 1,011 | 21 | **+990** | 2,962 |

## Head-to-head

Ricochet RL row and column · local MuJoCo (4,000 rallies scheduled per pairing). All other pairings · Cyberwave cloud (1,600 each).

Read across a row. Each cell shows **wins–losses** against the column opponent. Bold scores mark a winning record. Draws are omitted.

| Strategy | Ricochet RL | PlannerPro | Punch | Sniper | Predictor | Striker | Follower | Static |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ricochet RL | — | **217–87** | **184–86** | **146–79** | **129–73** | **129–76** | **498–98** | **1011–21** |
| PlannerPro | 87–217 | — | **42–25** | **30–28** | **27–21** | **31–27** | **126–36** | **297–11** |
| Punch | 86–184 | 25–42 | — | 27–33 | 25–29 | 30–31 | **123–42** | **313–13** |
| Sniper | 79–146 | 28–30 | **33–27** | — | 25–25 | **31–28** | **89–39** | **294–11** |
| Predictor | 73–129 | 21–27 | **29–25** | 25–25 | — | 25–26 | **92–31** | **284–8** |
| Striker | 76–129 | 27–31 | **31–30** | 28–31 | **26–25** | — | **91–38** | **294–11** |
| Follower | 98–498 | 36–126 | 42–123 | 39–89 | 31–92 | 38–91 | — | **265–46** |
| Static | 21–1011 | 11–297 | 13–313 | 11–294 | 8–284 | 11–294 | 46–265 | — |
<!-- /scoreboard -->

[Explore the scores and draws](https://balakhonoff.github.io/so101-hockey-league/#head-to-head)

The cloud tournament includes 27,530 rallies after paired physics checks. Draws contribute zero to the difference. Totals reflect different numbers of valid rallies. All five leaders beat Follower and Static in the statistical tests. No difference within the top five was statistically significant after correction for 21 comparisons.

[Read the findings](results/README.md) · [All 21 matchups](results/replication.md) · [Cloud CSV](results/replication.csv) · [Reproduce the run](cloud/README.md) · [Timing vs Mac](results/performance.md)

## Choose a starting point

| I want to… | Start here |
|---|---|
| Watch the robot play a person | [54-second film](https://balakhonoff.github.io/so101-hockey-league/) |
| Try the actual puck detector from a recording | [Eight-second sample and instructions](ROBOT.md#try-the-real-detector-without-hardware) |
| Play against my own SO-101 | [Hardware, overhead camera, registration, sweep, seven opponents and stop procedure](ROBOT.md) |
| Build the two-arm scene in my Cyberwave account | [Editable scene, four camera views and hosted controller](cloud/README.md) |
| Inspect or change a strategy | [Decision logic](players.py) · [Round robin](league.py) |

The physical player is an experimental port tested on logs, compressed video and an in-memory motor bus. The original rig appears in the film. The public port has not been tested on a live arm. Running the league and viewing the sample never opens a serial port or camera.

## What the v1 film shows

**Punch led on points.** It used a 15 mm forward stroke and won 130 scored rallies. Its head-to-head score against Striker was 7–7. The top five were statistically unresolved. A different treatment of invalid rallies put PlannerPro first.

| Demo time | What to look for |
|---|---|
| 00:04 | A 20-second sweep at 4× speed maps the red mallet's arc. |
| 00:09 | The real arm and simulator receive the same pan targets. |
| 00:12 | Two virtual arms play the round robin. The speed cuts show logged rallies. |
| 00:26 | Standings include 5,584 of 6,720 rallies after physics checks. |
| 00:34 | Overhead and wrist cameras show Punch playing a human. The pulse indicator follows recorded commands. |

## Where Cyberwave fits

The original Cyberwave scene supplied the SO-101, rink and camera geometry. I mirrored the robot in the exported MJCF, fitted the pan response to recorded motion and ran the **6,720 rallies in the film locally** in MuJoCo 3.3.0.

The newer [two-arm editor scene](cloud/README.md) was built in Cyberwave and checked by starting its MuJoCo simulation and capturing all four cameras. The [fivefold replication](results/protocol.md) runs separately in Cyberwave-hosted Python controllers. Each worker steps the entire two-arm model on the server, using noisy puck coordinates at 30 Hz. The editor shows the geometry. The hosted batch writes scores to logs. Neither benchmark measures live RGB perception.

[![Two SO-101s at the faceoff in a Cyberwave simulation](media/cyberwave-faceoff.jpg)](cloud/README.md)

## Seven opponents

| Controller | Decision |
|---|---|
| Static | Hold the middle of the goal. |
| Follower | Match the last observed lateral puck position. |
| Predictor | Project the crossing point including side rebounds. |
| Striker | Add a windup and lateral sweep for slow pucks. |
| Sniper | Offset a reachable block to angle its rebound toward a corner. |
| PlannerPro | Compare five pan commands accounting for lag and prepare for a return. |
| Punch | Trigger a short forward stroke near contact, subject to alignment and rail clearance. |

## Run it locally

Python 3.12, MuJoCo 3.3.0 and NumPy 2.2.6. No robot, camera, account or display is needed for the numerical tests. From a macOS or Linux terminal, run the following.

```sh
git clone https://github.com/balakhonoff/so101-hockey-league.git
cd so101-hockey-league
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest
python -m cloud.verify
python calibration.py
python replay.py
python report.py
```

The cloud verification command works offline. It checks all 800 starts against the saved controller logs, CSV and report. The last command rebuilds [games.md](games.md) from the supplied v1 CSV. Run `python report.py --publish-cloud` to regenerate the v2 report and both public scoreboards from [the cloud CSV](results/replication.csv). Start with 210 rallies, then repeat the full experiment.

```sh
python league.py --starts 5 --workers 2 --out smoke.csv
python report.py smoke.csv --starts 5
python league.py --workers 7 --out rerun.csv
python report.py rerun.csv
```

Read `smoke.md` and `rerun.md`. Use a fresh CSV name on every run. Reduce the worker count on smaller machines. The random seeds are fixed, but contact outcomes may vary across platforms.

### Reproduce the real-data checks

- [calibration.py](calibration.py) fits a circle to an earlier recorded sweep, then replays 1,549 pan commands from a separate game. The original simulation trace is stored alongside the measurements. The fitted simulation runs from the bundled XML. Expected tracking RMSE drops from 2.60° to 1.34°.
- [replay.py](replay.py) sends 3,578 recorded observations from the 15 mm game through the standalone Punch policy. The median absolute pan target error is 0.026°. Of 36 recorded pulses, 34 replay on exactly the same frame. The replay uses rounded inputs. It cannot measure how a different decision would have changed the puck's path.
- [Data notes](data/README.md) explain coordinates, timing, clips and the separate calibration sessions. The optional [hardware guide](ROBOT.md) covers the physical driver and its separate dependencies.

### Render goals

To recreate [three scored rallies](highlights.mp4) with the original timing, install FFmpeg, enable an OpenGL rendering context, and supply a local TrueType font. On macOS, for example, run

```sh
python -m pip install Pillow
python highlights.py --font "/System/Library/Fonts/Supplemental/Arial Bold.ttf" --out replay.mp4
```

The renderer verifies the selected results against the log before encoding. The 54-second film is an edited montage with real footage and music. The replay command renders the tournament excerpts only.

## Rules and interpretation

- In v1, all 21 matchups use the same 160 starts. Each start is played twice with controllers swapped. 32 starts place a resting puck near the left striker, 128 send a puck from midfield toward the left. Each controller receives both roles.
- Seed index i uses 2026122700 + i for the serve and 2026222700 + i for shared observation noise. The two players see mirrored coordinates at 30 Hz with two frames of delay, 1.2 mm Gaussian error per axis and 3.5% missing observations. Commands are delayed 44 ms. Physics steps at 1 ms with commands refreshed at most 4 ms apart.
- First goal or three seconds. The CSV score is +1 for a left goal scorer, -1 for a right goal scorer and 0 at timeout. The ms column records elapsed simulated milliseconds. The punches column counts applied pulses, including misses.
- Discard both legs for a matchup and start if either leg has a bat centre above 0.917 m, a puck exit outside the goal mouth, or numerical failure. Checks run at command refreshes. The report also counts individually flagged legs as draws to assess sensitivity.
- The summary sorts by wins minus losses. The original protocol also averages points across the six opponents with equal weights. Tests compare paired starts within each matchup. A first-place finish alone does not establish superiority. Short rallies, rigid grips, estimated friction and an approximate strike response limit transfer to a physical robot.

## Model and policy provenance

The local calibration snapshot in scene/ includes the 2026-12-27 18:03:56 registration and validation summary. Against recorded pan commands the fitted model reduced tracking RMSE from 2.60 to 1.34 degrees. A single 15 mm strike produced about 497 simulated versus 699 measured rink units/s. The second arm is a mirrored simulation. Real grip loss cannot occur in this model.

[players.py](players.py) contains the complete decision logic. The following revision IDs refer to the original development repository and are not needed to run the code. Predictor uses a7563c8, Striker uses 2c8dbdd, Sniper and PlannerPro use the cf0888a challengers on Striker with the recovery rule for PlannerPro. Punch combines the de5448a base with the 00344d9 decision logic. The simulated clock replaces the motor thread. Its calibrated lift and elbow offsets for a 15 mm stroke are +6.7873 and −7.7725 degrees. The pulse lasts 160 ms with a 450 ms cooldown. It requires alignment within 8 degrees and 50 rink units of clearance at each end. Only Punch uses this additional movement, so the comparison includes the motion repertoire as well as strategy.

## Reading the v1 standings

Punch led on mean points (52.848%) but tied Striker 7–7 in decisive rallies. No comparison among the top five survived multiple-testing correction. The alternative scoring rule puts PlannerPro first. Treat the top five as unresolved. Static lost significantly to every moving controller. Of 3,360 paired starts, 568 were excluded (16.9%). This is a material source of uncertainty, especially for Follower.

## Credits

Scene and SO-101 assets exported from Cyberwave. The second virtual player, policy benchmark, calibration and physical footage are part of this project. The demo uses an original instrumental generated with Sound.


## License

Original software and documentation are available under [MIT](LICENSE). See the [scope notice](NOTICE.md) for models, scene assets, third-party software and media.
