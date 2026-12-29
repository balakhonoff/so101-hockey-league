# Learning to play on the SO-101 arc

This is a local simulation experiment on the exported Cyberwave model. The seven competition strategies, original scoreboards, MJCF and physical player stay frozen. All runs here use MuJoCo 3.3.0 locally. No Cyberwave credits, camera, serial device or training service is required.

[Selected plays in slow motion](selfplay_runs/attack/examples.mp4) · [Attack scores](selfplay_runs/attack/README.md) · [Fixed control comparison](selfplay_runs/control.md) · [Fresh three-opponent test](selfplay_runs/replication/README.md)

## Ricochet RL follow-up

[The hybrid controller](RICOCHET.md) adds a short lateral search to the frozen Attack network. It passed all seven scripted comparisons and one of two neural comparisons in a separate 36,000-rally evaluation. The training descriptions below refer to the original policies.

## Results on the original league

Attack led in six of seven head-to-head margins in the 600-start evaluation. It beat Punch 28–15 and PlannerPro 29–17 but trailed Predictor 13–21. Only the wins against Static and Follower survived correction across seven tests. The schedule contained 8,400 rallies. Paired checks removed 550 starts (1,100 rallies). Of the remaining 7,300 rallies, 6,736 ended in a draw.

With the network disabled, the same controller family played one fixed option. Restricting to starts valid for both policies, the learned choices scored 28–15 vs Punch compared with 12–27 for the fixed choice. Against PlannerPro the corresponding scores were 28–16 and 23–26. This is evidence about one fixed option. It does not isolate the benefit of the 15 mm pulse or establish superiority over every script.

## Follow-up with frozen weights

The [plan](selfplay_runs/replication/plan.md) was committed before the new run. The [7,200 follow-up rallies](selfplay_runs/replication/README.md) repeated the signs of all three margins. Attack scored 50–38 against Punch, 57–41 against PlannerPro and 33–36 against Predictor. None passed correction on the primary test. Removing pairs with a leg above 3 m/s changed these to 39–9, 39–16 and 23–9. All three secondary comparisons passed Holm correction, but they describe a selected subset. The [threshold sweep](selfplay_runs/replication/speed.md) shows where that interpretation changes. The evidence does not establish a universal winner or a hardware advantage.

## The rail issue

[Loss replays](selfplay_runs/attack/losses.csv) found 59 of 87 counted losses against the five leading scripts had peak puck speed above 3 m/s. In all 59 cases the first sampled crossing was on the opponent's half, with the puck edge within 8.6 mm of a side rail. The peak reached 22.7 m/s. The 59 games involve only 27 distinct starts because the same serves are shared across opponents. The locations suggest a contact problem. They do not prove its cause.

Removing both legs if either sampled a speed above 3 m/s changes the Attack record against Predictor to 10–6 and yields a positive margin against all seven. Under that secondary check the Punch and PlannerPro comparisons also pass correction. The original league table keeps those games. The threshold may remove legitimate shots and cannot substitute for measured puck and rail dynamics. Run `python rail_audit.py .local/attack-test` on a newly completed Attack evaluation to regenerate the loss table.

## What the network controls

A small network chooses a move when it sees an incoming puck, then keeps that choice for the approach. The existing tracker and arc calibration translate the choice into targets at 30 Hz. On a different approach it can pick a different move. During play it sees a noisy delayed puck track, its own pan history and its own controller state. It never sees the other arm, the simulator velocity, the random seed, the opponent name or future measurements.

- **Pan.** Move along the calibrated arc. The learned players further restrict target positions to the central part of that arc (roughly 122 to 358 rink units). This reduces the chance of trapping a puck against a rail. All players have the original motor model, lag and lead caps.
- **Stroke.** Permit or veto a single existing Punch pulse. Shoulder lift and elbow follow one preset 15 mm stroke for 160 ms. The two degrees of freedom are lateral travel and a fixed forward stroke, not independent control of arm joints.
- **Guards.** Inherit Punch's intercept, alignment, edge and 450 ms cooldown rules. The new controllers also check actual lateral position, estimated pan rate below 85 degrees/s, requested pan difference below 8 degrees and estimated timing no more than 40 ms late. While the 210 ms pulse lock is active, requests are limited to within 3 degrees of measured pan inside the target interval.

These constraints narrow what the agent can try. They do not establish safe transfer. The virtual grip is rigid, the stroke response is approximate and the competition model does not run visual detection. The physical player is separate and does not expose either learned policy.

## How it learns

Both agents use Monte Carlo control over a discrete set of plays. Each training run starts from scratch. Half the opponents in expectation are self-play opponents. In the first round, both copies explore randomly. Later rounds draw a frozen opponent uniformly from earlier checkpoints. Other opponents are sampled from the five leading scripted players. The learner explores with probabilities 1, 0.66, 0.4356 and 0.287496 in the four rounds.

The training record holds each choice, 13 observed features and its discounted return. A player can make several choices during a rally. Both seats provide examples in self-play. Each round refits a 13–48–12 network with tanh activation on all experience so far, optimizing squared error for the chosen action with Adam. This estimates the value of a play under a mixture of continuation policies. The last checkpoint is frozen and selects the highest-valued available action, without exploration. There is no online search and no neural motor control.

| Run | Training rallies | Held-out rallies | Decision |
|---|---:|---:|---|
| [Pilot](selfplay_runs/pilot/README.md) | 9,600 | 5,600 | Six approaches with or without a pulse. The original slow-puck logic handles stationary shots. |
| [Attack](selfplay_runs/attack/README.md) | 16,000 | 8,400 | Adjusted intercepts, timed sweeps and six choices of lateral run-up and follow-through for slow pucks. |

Goals yield +1 for scoring and −1 for conceding, discounted by time from decision to finish. Draws yield zero. Attack also gets a small bonus (at most 0.095 per choice) for a fast return crossing midfield within a time window. Neither training run awards a win for a physics flag or a sampled puck speed above 3 m/s. Instead, the player on the half where peak speed occurred gets a small penalty. That location is a heuristic, not fault attribution. The extra speed threshold is a diagnostic choice, not a measured speed limit.

## How to check it

From the project root with a Python 3.12 virtual environment and the packages in requirements.txt, run the following. Use a fresh output directory each time. Only the league simulation and tests require MuJoCo. The decision replay needs NumPy alone.

```sh
python -m unittest test_selfplay test_league
python duel_report.py selfplay_runs/pilot/test.csv
python duel_report.py selfplay_runs/attack/test.csv
python compare_control.py selfplay_runs/attack/test.csv selfplay_runs/fixed/test.csv
python selfplay_replay.py selfplay_runs/pilot/net-3.npz
python selfplay_replay.py selfplay_runs/attack/net-3.npz --attack
```

The replay reads 3,578 frames of stored observations. Attack issued seven pulse requests, Pilot nine and the public Punch implementation 35 on the same track. No checked pulse or arc rule failed. Its checks cover requested targets and pulses only. It cannot infer how a match would have gone after a different action.

To retrain and rerun the experiments locally, use the commands below. For evaluation alone, substitute the corresponding saved checkpoint in selfplay_runs. Keep the --attack flag with the Attack checkpoint. The action meanings differ even though the shapes agree.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
python selfplay.py .local/pilot --rounds 4 --games 2400
python selfplay.py .local/validation --evaluate .local/pilot/net-3.npz --start 200000 --starts 400
python selfplay.py .local/attack --attack --rounds 4 --games 4000
python selfplay.py .local/attack-test --attack --evaluate .local/attack/net-3.npz --start 220000 --starts 600
python fixed_control.py .local/fixed
python selfplay.py .local/confirm --attack --evaluate selfplay_runs/attack/net-3.npz --start 240000 --starts 1200 --opponents Punch PlannerPro Predictor
python duel_report.py .local/confirm/test.csv
```

Training uses distinct starts from 10000 and 100000. Evaluation swaps sides on every start. Each report shows the original paired exclusions, a diagnostic speed filter, and an alternate margin if flagged legs are treated as draws. The original score is wins minus losses. A two-sided paired sign test with Holm adjustment covers the seven head-to-head comparisons within each run. Attack was designed after inspecting the pilot. The two checkpoints faced different test starts, so a change in raw margin between them is not a paired estimate of improvement. The fixed control uses the same starts as Attack against Punch and PlannerPro. It removes the network and retains the direct block with pulse permission and the long run-up.

To render four selected examples at half speed, install Pillow and FFmpeg. Use a local TrueType font. The renderer verifies the recorded outcomes, timings and pulse counts before rendering. It skips pairs with flags or sampled peak speeds over 3 m/s. It selects examples with different outcomes for illustration. See the full tables for performance.

```sh
python selfplay_film.py selfplay_runs/attack --font "/System/Library/Fonts/Supplemental/Arial Bold.ttf" --out replay.mp4
```
