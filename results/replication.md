# SO-101 air hockey · Round robin

33,600 rallies scheduled · 27,530 scored · 3035 paired starts excluded ({'lift': 1896, 'exit': 1139}) · 6215 Punch commands applied in scored rallies.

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

## Head-to-head

Read across a row. Each cell shows **wins–losses** against the column opponent. Bold scores mark a winning record. Draws are omitted.

| Strategy | PlannerPro | Punch | Sniper | Predictor | Striker | Follower | Static |
|:---|---:|---:|---:|---:|---:|---:|---:|
| PlannerPro | — | **42–25** | **30–28** | **27–21** | **31–27** | **126–36** | **297–11** |
| Punch | 25–42 | — | 27–33 | 25–29 | 30–31 | **123–42** | **313–13** |
| Sniper | 28–30 | **33–27** | — | 25–25 | **31–28** | **89–39** | **294–11** |
| Predictor | 21–27 | **29–25** | 25–25 | — | 25–26 | **92–31** | **284–8** |
| Striker | 27–31 | **31–30** | 28–31 | **26–25** | — | **91–38** | **294–11** |
| Follower | 36–126 | 42–123 | 39–89 | 31–92 | 38–91 | — | **265–46** |
| Static | 11–297 | 13–313 | 11–294 | 8–284 | 11–294 | 46–265 | — |

## Scoring used in the original protocol

The standings above use total wins minus losses. The original ranking gives each opponent equal weight, since physics exclusions can leave different numbers of valid rallies.

| Rank | Player | Mean points (%) |
|---:|:---|---:|
| 1 | PlannerPro | 52.528 |
| 2 | Punch | 52.192 |
| 3 | Sniper | 52.067 |
| 4 | Predictor | 52.021 |
| 5 | Striker | 52.012 |
| 6 | Follower | 48.855 |
| 7 | Static | 40.325 |

Each opponent has equal weight. A win earns 1, a draw 0.5 and a loss 0. Ranking is descriptive.

## All matchups

W and L are from A’s perspective. Paired wins compare net goals across both side assignments. Tied pairs contribute to standings but drop out of the two-sided exact sign test. Holm correction covers all 21 tests.

| A | B | W | L | D | Pairs A | Pairs B | Raw p | Holm p |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Static | Follower | 46 | 265 | 1017 | 38 | 229 | 1.958e-34 | 3.132e-33 |
| Static | Predictor | 8 | 284 | 1148 | 5 | 261 | 1.837e-70 | 3.307e-69 |
| Static | Striker | 11 | 294 | 1129 | 5 | 263 | 4.769e-71 | 9.062e-70 |
| Static | Sniper | 11 | 294 | 1129 | 5 | 265 | 1.238e-71 | 2.475e-70 |
| Static | PlannerPro | 11 | 297 | 1120 | 6 | 265 | 2.806e-70 | 4.77e-69 |
| Static | Punch | 13 | 313 | 1106 | 3 | 269 | 8.84e-76 | 1.856e-74 |
| Follower | Predictor | 31 | 92 | 1023 | 24 | 83 | 8.578e-09 | 1.115e-07 |
| Follower | Striker | 38 | 91 | 979 | 31 | 81 | 2.528e-06 | 3.033e-05 |
| Follower | Sniper | 39 | 89 | 966 | 30 | 77 | 6.278e-06 | 6.905e-05 |
| Follower | PlannerPro | 36 | 126 | 954 | 25 | 104 | 1.196e-12 | 1.793e-11 |
| Follower | Punch | 42 | 123 | 917 | 30 | 101 | 3.502e-10 | 4.903e-09 |
| Predictor | Striker | 25 | 26 | 1345 | 7 | 9 | 0.8036 | 1 |
| Predictor | Sniper | 25 | 25 | 1340 | 7 | 8 | 1 | 1 |
| Predictor | PlannerPro | 21 | 27 | 1268 | 16 | 23 | 0.3368 | 1 |
| Predictor | Punch | 29 | 25 | 1324 | 15 | 12 | 0.7011 | 1 |
| Striker | Sniper | 28 | 31 | 1331 | 2 | 4 | 0.6875 | 1 |
| Striker | PlannerPro | 27 | 31 | 1246 | 20 | 24 | 0.6516 | 1 |
| Striker | Punch | 31 | 30 | 1305 | 15 | 14 | 1 | 1 |
| Sniper | PlannerPro | 28 | 30 | 1250 | 21 | 24 | 0.766 | 1 |
| Sniper | Punch | 33 | 27 | 1304 | 18 | 12 | 0.3616 | 1 |
| PlannerPro | Punch | 42 | 25 | 1209 | 35 | 19 | 0.04022 | 0.4022 |

## Sensitivity check

Count only the flagged rally as a draw and retain its partner. Exclusions in the main ranking can depend on play style. This alternative is descriptive.

| Player | Excluded pairs in main analysis | Alternative mean points (%) |
|---|---:|---:|
| PlannerPro | 926 | 52.219 |
| Punch | 851 | 52.177 |
| Sniper | 810 | 51.995 |
| Striker | 801 | 51.964 |
| Predictor | 767 | 51.958 |
| Follower | 1363 | 48.964 |
| Static | 552 | 40.724 |
