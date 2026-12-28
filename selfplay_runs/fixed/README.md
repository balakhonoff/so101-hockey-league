# Frozen agent vs league

2,400 local MuJoCo rallies. Start IDs 220000 to 220599. Each opponent faced the agent twice per start, swapping sides.
The agent requested 1,495 pulses across all rallies. These are requests, not confirmed hits.

W, L and D count rallies from the agent’s perspective. Excluded pairs lose both legs. Alternate margin replaces each flagged leg with a draw. Paired wins compare the net score from both legs. Exact two-sided sign tests omit tied pairs. Holm adjustment spans all opponents in each table. The extra speed check is descriptive.

## Original league checks

| Opponent | W | L | W−L | D | Excluded pairs | Alternate margin | Paired W–L | p | Holm p |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PlannerPro | 23 | 27 | -4 | 1016 | 67 | -7 | 20–23 | 0.7608 | 0.7608 |
| Punch | 13 | 27 | -14 | 1016 | 72 | -20 | 12–24 | 0.06525 | 0.1305 |

## Sensitivity check excluding peak puck speeds above 3 m/s

| Opponent | W | L | W−L | D | Excluded pairs | Alternate margin | Paired W–L | p | Holm p |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PlannerPro | 16 | 12 | +4 | 978 | 97 | -2 | 15–11 | 0.5572 | 1 |
| Punch | 10 | 9 | +1 | 973 | 104 | -8 | 9–8 | 1 | 1 |
