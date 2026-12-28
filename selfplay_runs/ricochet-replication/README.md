# Frozen agent vs league

32,000 local MuJoCo rallies. Start IDs 1000000 to 1015999. Each opponent faced the agent twice per start, swapping sides.
The agent requested 5,464 pulses across all rallies. These are requests, not confirmed hits.

W, L and D count rallies from the agent’s perspective. Excluded pairs lose both legs. Alternate margin replaces each flagged leg with a draw. Paired wins compare the net score from both legs. Exact two-sided sign tests omit tied pairs. Holm adjustment spans all opponents in each table. The extra speed check is descriptive.

## Original league checks

| Opponent | W | L | W−L | D | Excluded pairs | Alternate margin | Paired W–L | p | Holm p |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Attack | 438 | 459 | -21 | 30941 | 81 | -23 | 339–363 | 0.3854 | 0.3854 |

## Sensitivity check excluding peak puck speeds above 3 m/s

| Opponent | W | L | W−L | D | Excluded pairs | Alternate margin | Paired W–L | p | Holm p |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Attack | 412 | 437 | -25 | 30689 | 231 | -25 | 317–344 | 0.3119 | 0.3119 |
