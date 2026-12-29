# Ricochet RL | SO-101 air hockey

[All scores and adjusted tests](selfplay_runs/ricochet/README.md) · [Net goals and draw rates](selfplay_runs/ricochet/effects.md) · [Four example rallies](selfplay_runs/ricochet/examples.mp4) · [Raw data](selfplay_runs/ricochet/test.csv) · [Recorded inputs](selfplay_runs/ricochet/replay.json)

**[Play back the real SO-101 session](selfplay_runs/real/README.md)** · [Train the network](SELFPLAY.md) · [Watch the simulation](https://balakhonoff.github.io/so101-hockey-league/#ricochet)

I took this controller to the table with the same weights. The defense was my favorite part. It felt smarter than the previous bot, even though I barely saw it jab. The real round ran for 151 seconds. The scores below come from simulation.

## Head-to-head in local MuJoCo

Ricochet RL beat **all seven scripted players** under the original league checks. It passed **eight of nine** comparisons in the wider test, which also included the two previous self-play networks. Pilot narrowly passed the threshold. Attack did not. The [larger independent Attack test](selfplay_runs/ricochet-replication/README.md) found no clear winner. Under a [retrospective correction across all ten comparisons](selfplay_runs/ricochet-replication/joint.md), only the seven scripted comparisons passed. These results apply to this local MuJoCo simulation on the Cyberwave-exported scene.

| Rival | Wins | Losses | Net | Adjusted p |
|:---|---:|---:|---:|---:|
| Static | 1,011 | 21 | +990 | <0.0001 |
| Follower | 498 | 98 | +400 | <0.0001 |
| Predictor | 129 | 73 | +56 | 0.00031 |
| Striker | 129 | 76 | +53 | 0.00075 |
| Sniper | 146 | 79 | +67 | <0.0001 |
| PlannerPro | 217 | 87 | +130 | <0.0001 |
| Punch | 184 | 86 | +98 | <0.0001 |
| Pilot | 80 | 54 | +26 | 0.04959 |
| Attack | 80 | 67 | +13 | 0.2352 |

Wins and losses count goals in valid rallies. Of 36,000 rallies, the paired checks excluded 4,176. Of the remaining 31,824, 28,709 (90.2%) timed out. For example, the 98-goal margin over Punch amounts to 2.91 extra goals per 100 valid rallies. Against Attack the margin was just 0.33 per 100. Ricochet RL had a positive net score from each seat against all seven scripts. Attack led by four when Ricochet RL received the opening serve or started with the stationary puck.

The [high-speed check](selfplay_runs/ricochet/README.md) gave the same eight passing comparisons. Under the alternate rule of keeping valid legs of flagged pairs, all nine margins remained positive. Exclusions are substantial, especially for Follower (713 of 2,000 starts). The simulator can produce implausibly fast shots near the rails. Neither diagnostic corrects that contact model.

The replay shows two wins, one loss and one draw. These four plays illustrate the controller. Use the full schedule for scoring.

## Independent evaluation protocol

Frozen before the first evaluation on IDs 700000 through 701999. The local MuJoCo scene, time limit, action limits, referee and seven scripts are unchanged. The agent is the frozen Attack network with an observation-only lateral planner and wide return cover. Development included the previous tests, moving starts in 300000–300624 and a prototype screen on 310000–310699. The final version uses the measured angle for a missing older command during startup.

## Success criterion

Use all 2,000 new starts per rival with the original mix of serves. Play each twice with seats swapped. Test the seven league scripts plus both previous frozen neural policies (Pilot and Attack), for 36,000 rallies. No interim tests, early stopping, replacements or additional starts. Publish the entire schedule regardless of outcome.

A flagged exit, lift or physics issue removes both legs of that matchup for that start. Keep fast pucks in the primary evaluation. Count wins, losses and draws from Ricochet RL's perspective. For each rival, sum scores within each pair, omit zero sums from the exact two-sided sign test and apply Holm adjustment to the nine p-values. Success requires more wins than losses, more positive than negative pairs and adjusted p below 0.05 **for each rival**. This accounts for shared starts between seats and controls the family-wise error rate across opponents.

Report two descriptive checks. First, count an invalid leg as a draw while retaining its counterpart. Second, exclude pairs where either leg has a sampled peak puck speed above 3 m/s. Neither check changes the primary result.

## Reproduction

Use Python 3.12 with requirements.txt and a C++17 compiler. From the project root use a fresh destination.

```sh
mkdir -p .local
clang++ -std=c++17 -O3 -shared -fPIC intercept.cpp -o .local/intercept.so
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
python -m unittest test_ricochet
python ricochet_eval.py .local/ricochet-test --workers 8
python duel_report.py .local/ricochet-test/test.csv
```

## Where the choices come from

Ricochet RL combines the [Attack policy](SELFPLAY.md) trained in 16,000 rallies with a small model-based search. It uses the same weights throughout evaluation. The network still selects an incoming play, permits or vetoes the guarded 15 mm stroke and selects the run-up for a slow puck. The planner only refines pan. It cannot trigger a stroke. New weights were not trained for this comparison.

1. On approach, take the delayed puck track, measured pan and the previous two pan requests. Estimate the state after the 67 ms camera lag and 44 ms command lag. Estimate the current pan velocity from the last measured change and a simple motor response.
2. Compare the learned target with 17 alternatives on the same arc. Allow a later reversal, then issue only the first command. Use five possible puck paths to allow for imperfect velocity estimates. The objective rewards forward pace and projected shots through the goal, with penalties for missed paths and large requests. Low scores fall back to the network's play.
3. As the puck travels away, anticipate a possible wide return, allowing for a side-wall rebound. Keep the same target limits and pulse lock as Attack.

The search receives no simulated body positions, future observations, opponent identity or serve ID. The referee measures the outcome and peak speed separately. The approximation in intercept.cpp does not replace the league simulator. Decisions are made at the original 30 Hz. The native helper was built with Apple Clang 21 on arm64. Results near contacts may depend on the platform and compiler.

## Offline checks

Run `python ricochet_review.py` with the helper built. The input is the stored overhead detection track and measured pan angles from one real game. All policies read the same trace. Their decisions cannot change later frames.

| Policy | Pulse requests | Requests at least 24° from measured pan | Direction changes over 18° | Checked violations |
|:---|---:|---:|---:|---:|
| Punch | 35 | 62 | 61 | 0 |
| Attack | 7 | 24 | 35 | 0 |
| Ricochet RL | 9 | 31 | 47 | 0 |

Over 3,578 frames, Ricochet RL searched 167 times and accepted a solution 107 times. With the search retained, replacing the network with fixed play changed 209 requests by more than one degree. The lead and reversal counts describe requests before the simulated servo limit. Reversals count sign changes in target minus measured pan where that difference changes by more than 18°. They do not measure physical motion. No camera or motor was connected. Grip retention, force, timing under live vision and real scoring remain unverified.

## Additional analyses

```sh
python ricochet_review.py .local/ricochet-test/test.csv
python ricochet_control.py .local/ricochet-control --run
python ricochet_control.py .local/ricochet-control
```

The first command uses complete pairs to estimate net goals per 100 valid rallies. The control run isolates the network and lateral planning on two rivals using the old development schedule. It reuses the archived Attack and fixed-action scores. Both analyses are descriptive.

For a few illustrative plays at half speed, install Pillow and FFmpeg. Supply a local font. The renderer replays the selected rallies, validates their scores, times and pulse counts, and skips pairs with flags or speeds above 3 m/s. It deliberately includes a loss and a timeout when available.

```sh
python selfplay_film.py .local/ricochet-test --font "/System/Library/Fonts/Supplemental/Arial Bold.ttf" --out .local/ricochet.mp4
```

### What the control showed

[All four configurations](selfplay_runs/ricochet-control/README.md) faced the same old starts against PlannerPro and Punch. The comparison retains a start only when both seats passed the league checks in all four configurations. Against Punch, the net scores were −8 with fixed play, +15 with learning, +41 with fixed play and planning, and +44 with learning and planning. Against PlannerPro they were +1, +16, +29 and +37, respectively.

The larger change here came from planning. With planning already enabled, choosing plays with the network added three net goals against Punch and eight against PlannerPro. With the extra speed exclusion the corresponding changes were zero and six. These development comparisons do not establish a separate statistically significant effect of the neural component.

## Independent Attack replication protocol

The original fixed test passed eight of nine comparisons, including the seven league scripts. Attack was the only comparison to miss the criterion. Ricochet RL led 80–67 with 67 positive and 53 negative pairs, adjusted p = 0.2352. This result stays in the report. The following follow-up was designed **after** that result.

Keep all code, both controllers and the scoring rules from the league test. Run exactly 16,000 fresh starts against Attack only (1000000–1015999, 32,000 rallies), once, with no interim tests, pooling, adjustments to either policy or further extensions. Use a two-sided exact paired sign test on valid pairs with both a positive goal margin and more positive than negative pairs, at 0.05 for this single independent replication. Keep high-speed shots. Also report both descriptive sensitivity checks and a retrospective Holm adjustment over all ten primary p-values, retaining both Attack tests. Do not revise the nine-opponent pass count.

The first comparison had 120 non-tied pairs per 2,000 starts and a sign difference of 14. For sizing only, assuming those rates repeat, 16,000 starts give a normal approximation of 3.61 standard deviations under the null scaling, or about 95% power at two-sided 0.05. The initial estimate is noisy. A smaller true effect would have less power.

```sh
python ricochet_replication.py .local/ricochet-replication --workers 8
python duel_report.py .local/ricochet-replication/test.csv
```

### Replication result

[Follow-up scores](selfplay_runs/ricochet-replication/README.md) · [32,000 raw rows](selfplay_runs/ricochet-replication/test.csv) · [All ten comparisons](selfplay_runs/ricochet-replication/joint.md)

Ricochet RL scored **438 wins, 459 losses and 30,941 draws** in 31,838 valid rallies against Attack. Eighty-one pairs were excluded. The paired count was 339 positive vs 363 negative starts (p = 0.3854). This reverses the small observed margin in the first test. There is no evidence of a decisive advantage in either direction. The difference of −0.066 net goals per 100 rallies is small. The speed check also showed a negative margin (412–437). Treating individual invalid legs as draws gave −23.

The seat difference was much larger than the overall margin. Ricochet RL scored 163–283 in the first seat and 275–176 in the second. These descriptive splits include stationary starts and are a reason to keep the paired design. They do not isolate the cause of any difference.

Across the original nine comparisons, Pilot narrowly passed (adjusted p = 0.04959). Including both Attack checks in a retrospective ten-test adjustment raises Pilot to 0.07438. All seven original league scripts remain below 0.001 in that check. The evidence supports recommending Ricochet RL against the seven scripted players in this simulator. It does not establish superiority over both earlier neural controllers or readiness for live hardware.

```sh
python ricochet_joint.py selfplay_runs/ricochet/test.csv selfplay_runs/ricochet-replication/test.csv
```
