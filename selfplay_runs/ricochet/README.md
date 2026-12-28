# Frozen agent vs league

36,000 local MuJoCo rallies. Start IDs 700000 to 701999. Each opponent faced the agent twice per start, swapping sides.
The agent requested 5,640 pulses across all rallies. These are requests, not confirmed hits.

W, L and D count rallies from the agent’s perspective. Excluded pairs lose both legs. Alternate margin replaces each flagged leg with a draw. Paired wins compare the net score from both legs. Exact two-sided sign tests omit tied pairs. Holm adjustment spans all opponents in each table. The extra speed check is descriptive.

## Original league checks

| Opponent | W | L | W−L | D | Excluded pairs | Alternate margin | Paired W–L | p | Holm p |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Static | 1011 | 21 | +990 | 2962 | 3 | +992 | 891–17 | 4.417e-238 | 3.975e-237 |
| Follower | 498 | 98 | +400 | 1978 | 713 | +483 | 409–67 | 6.416e-61 | 5.133e-60 |
| Predictor | 129 | 73 | +56 | 3294 | 252 | +48 | 126–70 | 7.705e-05 | 0.0003082 |
| Striker | 129 | 76 | +53 | 3273 | 261 | +40 | 124–72 | 0.0002499 | 0.0007498 |
| Sniper | 146 | 79 | +67 | 3245 | 265 | +56 | 142–75 | 6.351e-06 | 3.176e-05 |
| PlannerPro | 217 | 87 | +130 | 3182 | 257 | +129 | 207–79 | 2.164e-14 | 1.515e-13 |
| Punch | 184 | 86 | +98 | 3094 | 318 | +97 | 169–79 | 1.109e-08 | 6.653e-08 |
| Pilot | 80 | 54 | +26 | 3848 | 9 | +25 | 70–45 | 0.02479 | 0.04959 |
| Attack | 80 | 67 | +13 | 3833 | 10 | +12 | 67–53 | 0.2352 | 0.2352 |

## Sensitivity check excluding peak puck speeds above 3 m/s

| Opponent | W | L | W−L | D | Excluded pairs | Alternate margin | Paired W–L | p | Holm p |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Static | 1010 | 20 | +990 | 2958 | 6 | +993 | 890–16 | 3.246e-239 | 2.921e-238 |
| Follower | 406 | 54 | +352 | 1784 | 878 | +467 | 341–38 | 4.987e-62 | 3.99e-61 |
| Predictor | 102 | 43 | +59 | 3135 | 360 | +50 | 99–41 | 1.033e-06 | 4.132e-06 |
| Striker | 99 | 45 | +54 | 3102 | 377 | +46 | 96–43 | 8.118e-06 | 2.436e-05 |
| Sniper | 116 | 47 | +69 | 3069 | 384 | +60 | 113–45 | 6.204e-08 | 3.102e-07 |
| PlannerPro | 172 | 55 | +117 | 2983 | 395 | +121 | 163–48 | 7.676e-16 | 5.373e-15 |
| Punch | 158 | 51 | +107 | 2925 | 433 | +106 | 145–46 | 3.862e-13 | 2.317e-12 |
| Pilot | 76 | 51 | +25 | 3839 | 17 | +25 | 68–43 | 0.0223 | 0.0446 |
| Attack | 76 | 60 | +16 | 3816 | 24 | +13 | 64–48 | 0.1561 | 0.1561 |
