# Frozen agent vs league

7,200 local MuJoCo rallies. Start IDs 240000 to 241199. Each opponent faced the agent twice per start, swapping sides.
The agent requested 1,844 pulses across all rallies. These are requests, not confirmed hits.

W, L and D count rallies from the agent’s perspective. Excluded pairs lose both legs. Alternate margin replaces each flagged leg with a draw. Paired wins compare the net score from both legs. Exact two-sided sign tests omit tied pairs. Holm adjustment spans all opponents in each table. The extra speed check is descriptive.

## Original league checks

| Opponent | W | L | W−L | D | Excluded pairs | Alternate margin | Paired W–L | p | Holm p |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Punch | 50 | 38 | +12 | 2016 | 148 | +10 | 47–34 | 0.1821 | 0.4121 |
| PlannerPro | 57 | 41 | +16 | 2052 | 125 | +16 | 52–37 | 0.1374 | 0.4121 |
| Predictor | 33 | 36 | -3 | 2077 | 127 | -4 | 31–34 | 0.8043 | 0.8043 |

## Sensitivity check excluding peak puck speeds above 3 m/s

| Opponent | W | L | W−L | D | Excluded pairs | Alternate margin | Paired W–L | p | Holm p |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Punch | 39 | 9 | +30 | 1910 | 221 | +29 | 38–8 | 9.248e-06 | 2.774e-05 |
| PlannerPro | 39 | 16 | +23 | 1951 | 197 | +25 | 35–13 | 0.002088 | 0.004176 |
| Predictor | 23 | 9 | +14 | 1982 | 193 | +15 | 22–8 | 0.01612 | 0.01612 |
