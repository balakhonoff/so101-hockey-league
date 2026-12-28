# Frozen agent vs league

5,600 local MuJoCo rallies. Start IDs 200000 to 200399. Each opponent faced the agent twice per start, swapping sides.
The agent requested 999 pulses across all rallies. These are requests, not confirmed hits.

W, L and D count rallies from the agent’s perspective. Excluded pairs lose both legs. Alternate margin replaces each flagged leg with a draw. Paired wins compare the net score from both legs. Exact two-sided sign tests omit tied pairs. Holm adjustment spans all opponents in each table. The extra speed check is descriptive.

## Original league checks

| Opponent | W | L | W−L | D | Excluded pairs | Alternate margin | Paired W–L | p | Holm p |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Static | 156 | 4 | +152 | 640 | 0 | +152 | 143–3 | 1.163e-38 | 8.143e-38 |
| Follower | 60 | 19 | +41 | 511 | 105 | +46 | 56–16 | 2.397e-06 | 1.438e-05 |
| Predictor | 7 | 11 | -4 | 712 | 35 | -5 | 6–10 | 0.4545 | 1 |
| Striker | 7 | 13 | -6 | 708 | 36 | -7 | 6–12 | 0.2379 | 1 |
| Sniper | 8 | 10 | -2 | 706 | 38 | -3 | 7–9 | 0.8036 | 1 |
| PlannerPro | 10 | 14 | -4 | 696 | 40 | -6 | 9–13 | 0.5235 | 1 |
| Punch | 9 | 14 | -5 | 693 | 42 | -6 | 8–13 | 0.3833 | 1 |

## Sensitivity check excluding peak puck speeds above 3 m/s

| Opponent | W | L | W−L | D | Excluded pairs | Alternate margin | Paired W–L | p | Holm p |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Static | 156 | 4 | +152 | 640 | 0 | +152 | 143–3 | 1.163e-38 | 8.143e-38 |
| Follower | 50 | 8 | +42 | 478 | 132 | +49 | 47–6 | 5.805e-09 | 3.483e-08 |
| Predictor | 5 | 4 | +1 | 687 | 52 | -1 | 4–3 | 1 | 1 |
| Striker | 5 | 5 | +0 | 684 | 53 | -2 | 4–4 | 1 | 1 |
| Sniper | 5 | 5 | +0 | 686 | 52 | -2 | 4–4 | 1 | 1 |
| PlannerPro | 7 | 4 | +3 | 669 | 60 | +0 | 6–3 | 0.5078 | 1 |
| Punch | 6 | 6 | +0 | 666 | 61 | -2 | 5–5 | 1 | 1 |
