# SO-101 air hockey · Round robin

6,720 rallies scheduled · 5,584 scored · 568 paired starts excluded ({'exit': 301, 'lift': 267}) · 1216 Punch commands applied in scored rallies.

| Rank | Player | Wins | Losses | Draws | Mean points (%) |
|---:|:---|---:|---:|---:|---:|
| 1 | Punch | 130 | 38 | 1438 | 52.848 |
| 2 | Striker | 112 | 25 | 1493 | 52.737 |
| 3 | PlannerPro | 118 | 29 | 1473 | 52.619 |
| 4 | Predictor | 104 | 21 | 1511 | 52.546 |
| 5 | Sniper | 108 | 28 | 1494 | 52.517 |
| 6 | Follower | 84 | 123 | 1135 | 48.222 |
| 7 | Static | 20 | 412 | 1272 | 38.511 |

Each opponent has equal weight. A win earns 1, a draw 0.5 and a loss 0. Ranking is descriptive.

## All matchups

W and L are from A’s perspective. Paired wins compare net goals across both side assignments. Tied pairs contribute to standings but drop out of the two-sided exact sign test. Holm correction covers all 21 tests.

| A | B | W | L | D | Pairs A | Pairs B | Raw p | Holm p |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Static | Follower | 8 | 63 | 181 | 5 | 50 | 2.136e-10 | 3.417e-09 |
| Static | Predictor | 2 | 65 | 223 | 1 | 59 | 1.058e-16 | 1.905e-15 |
| Static | Striker | 2 | 67 | 219 | 1 | 62 | 1.388e-17 | 2.776e-16 |
| Static | Sniper | 4 | 66 | 218 | 3 | 60 | 9.048e-15 | 1.538e-13 |
| Static | PlannerPro | 1 | 71 | 226 | 1 | 60 | 5.378e-17 | 1.022e-15 |
| Static | Punch | 3 | 80 | 205 | 1 | 67 | 4.676e-19 | 9.819e-18 |
| Follower | Predictor | 3 | 21 | 198 | 2 | 19 | 0.0002213 | 0.002655 |
| Follower | Striker | 2 | 24 | 188 | 1 | 21 | 1.097e-05 | 0.0001645 |
| Follower | Sniper | 2 | 23 | 191 | 1 | 21 | 1.097e-05 | 0.0001645 |
| Follower | PlannerPro | 8 | 19 | 191 | 6 | 16 | 0.05248 | 0.5773 |
| Follower | Punch | 6 | 28 | 186 | 4 | 25 | 0.0001037 | 0.001348 |
| Predictor | Striker | 3 | 4 | 277 | 1 | 2 | 1 | 1 |
| Predictor | Sniper | 3 | 3 | 278 | 1 | 1 | 1 | 1 |
| Predictor | PlannerPro | 6 | 5 | 263 | 5 | 4 | 1 | 1 |
| Predictor | Punch | 6 | 4 | 272 | 5 | 3 | 0.7266 | 1 |
| Striker | Sniper | 5 | 4 | 279 | 1 | 0 | 1 | 1 |
| Striker | PlannerPro | 5 | 7 | 270 | 4 | 6 | 0.7539 | 1 |
| Striker | Punch | 7 | 7 | 260 | 6 | 6 | 1 | 1 |
| Sniper | PlannerPro | 4 | 8 | 268 | 3 | 7 | 0.3438 | 1 |
| Sniper | Punch | 8 | 6 | 260 | 7 | 5 | 0.7744 | 1 |
| PlannerPro | Punch | 8 | 5 | 255 | 6 | 3 | 0.5078 | 1 |

## Sensitivity check

Count only the flagged rally as a draw and retain its partner. Exclusions in the main ranking can depend on play style. This alternative is descriptive.

| Player | Excluded pairs in main analysis | Alternative mean points (%) |
|---|---:|---:|
| PlannerPro | 150 | 52.708 |
| Punch | 157 | 52.682 |
| Striker | 145 | 52.604 |
| Predictor | 142 | 52.474 |
| Sniper | 145 | 52.396 |
| Follower | 289 | 48.359 |
| Static | 108 | 38.776 |
