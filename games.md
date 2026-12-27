# SO-101 air hockey · Round robin

6,720 rallies scheduled · 5,584 scored · 568 paired starts excluded ({'exit': 301, 'lift': 267}) · 1216 Punch commands applied in scored rallies.

## Wins minus losses

| Strategy | What it does | Wins | Losses | Difference | Draws |
|:---|:---|---:|---:|---:|---:|
| Punch | Adds a 15 mm forward strike near contact | 130 | 38 | **+92** | 1,438 |
| PlannerPro | Accounts for motor lag and covers the next shot | 118 | 29 | **+89** | 1,473 |
| Striker | Winds up and sweeps at slow pucks | 112 | 25 | **+87** | 1,493 |
| Predictor | Predicts the intercept, including bounces | 104 | 21 | **+83** | 1,511 |
| Sniper | Angles the rebound toward a corner | 108 | 28 | **+80** | 1,494 |
| Follower | Follows the puck's current position | 84 | 123 | **-39** | 1,135 |
| Static | Holds the center of the goal | 20 | 412 | **-392** | 1,272 |

## Head-to-head

Read across a row. Each cell shows **wins–losses** against the column opponent. Bold scores mark a winning record. Draws are omitted.

| Strategy | Punch | PlannerPro | Striker | Predictor | Sniper | Follower | Static |
|:---|---:|---:|---:|---:|---:|---:|---:|
| Punch | — | 5–8 | 7–7 | 4–6 | 6–8 | **28–6** | **80–3** |
| PlannerPro | **8–5** | — | **7–5** | 5–6 | **8–4** | **19–8** | **71–1** |
| Striker | 7–7 | 5–7 | — | **4–3** | **5–4** | **24–2** | **67–2** |
| Predictor | **6–4** | **6–5** | 3–4 | — | 3–3 | **21–3** | **65–2** |
| Sniper | **8–6** | 4–8 | 4–5 | 3–3 | — | **23–2** | **66–4** |
| Follower | 6–28 | 8–19 | 2–24 | 3–21 | 2–23 | — | **63–8** |
| Static | 3–80 | 1–71 | 2–67 | 2–65 | 4–66 | 8–63 | — |

## Scoring used in the original protocol

The standings above use total wins minus losses. The original ranking gives each opponent equal weight, since physics exclusions can leave different numbers of valid rallies.

| Rank | Player | Mean points (%) |
|---:|:---|---:|
| 1 | Punch | 52.848 |
| 2 | Striker | 52.737 |
| 3 | PlannerPro | 52.619 |
| 4 | Predictor | 52.546 |
| 5 | Sniper | 52.517 |
| 6 | Follower | 48.222 |
| 7 | Static | 38.511 |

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
