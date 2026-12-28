# Frozen agent vs league

8,400 local MuJoCo rallies. Start IDs 220000 to 220599. Each opponent faced the agent twice per start, swapping sides.
The agent requested 1,972 pulses across all rallies. These are requests, not confirmed hits.

W, L and D count rallies from the agent’s perspective. Excluded pairs lose both legs. Alternate margin replaces each flagged leg with a draw. Paired wins compare the net score from both legs. Exact two-sided sign tests omit tied pairs. Holm adjustment spans all opponents in each table. The extra speed check is descriptive.

## Original league checks

| Opponent | W | L | W−L | D | Excluded pairs | Alternate margin | Paired W–L | p | Holm p |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Static | 237 | 2 | +235 | 959 | 1 | +235 | 209–1 | 2.565e-61 | 1.795e-60 |
| Follower | 108 | 20 | +88 | 688 | 192 | +100 | 97–19 | 8.63e-14 | 5.178e-13 |
| Predictor | 13 | 21 | -8 | 1026 | 70 | -8 | 13–20 | 0.2962 | 0.8886 |
| Striker | 21 | 18 | +3 | 1031 | 65 | +1 | 21–17 | 0.6271 | 1 |
| Sniper | 19 | 16 | +3 | 1033 | 66 | +3 | 19–15 | 0.6076 | 1 |
| PlannerPro | 29 | 17 | +12 | 1004 | 75 | +12 | 28–15 | 0.06599 | 0.2979 |
| Punch | 28 | 15 | +13 | 995 | 81 | +11 | 27–14 | 0.05958 | 0.2979 |

## Sensitivity check excluding peak puck speeds above 3 m/s

| Opponent | W | L | W−L | D | Excluded pairs | Alternate margin | Paired W–L | p | Holm p |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Static | 236 | 2 | +234 | 958 | 2 | +234 | 208–1 | 5.105e-61 | 3.573e-60 |
| Follower | 90 | 7 | +83 | 633 | 235 | +98 | 81–6 | 7.034e-18 | 4.221e-17 |
| Predictor | 10 | 6 | +4 | 986 | 99 | +2 | 10–6 | 0.4545 | 0.4545 |
| Striker | 16 | 5 | +11 | 971 | 104 | +9 | 16–5 | 0.0266 | 0.07981 |
| Sniper | 11 | 3 | +8 | 974 | 106 | +7 | 11–3 | 0.05737 | 0.1147 |
| PlannerPro | 23 | 6 | +17 | 963 | 104 | +16 | 22–5 | 0.001514 | 0.006055 |
| Punch | 22 | 3 | +19 | 953 | 111 | +17 | 21–3 | 0.0002772 | 0.001386 |
