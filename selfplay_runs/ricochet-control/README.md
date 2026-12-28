# Do the weights still matter with lookahead?

These are exploratory comparisons on the original Attack development starts 220000–220599. Each cell gives wins and losses against the same opponent. Both seats must be valid under all four configurations, so the counts differ from a standalone duel. A higher net score is better. No results here enter the primary test.

Fixed play always selects the direct block, permits the guarded pulse and uses a long run-up. Learned play uses the same frozen Attack weights in both columns. Planning enables both the short-horizon search and the wider return cover.

| Rival | Speed | Starts | Fixed | Learned | Fixed + planning | Learned + planning | Net change from enabling learning with planning |
|:---|:---|---:|---:|---:|---:|---:|---:|
| PlannerPro | All | 487 | 21–20 | 25–9 | 56–27 | 56–19 | +8 |
| Punch | All | 465 | 12–20 | 24–9 | 57–16 | 53–9 | +3 |
| PlannerPro | Up to 3 m/s | 442 | 14–10 | 19–2 | 42–18 | 43–13 | +6 |
| Punch | Up to 3 m/s | 422 | 7–7 | 17–3 | 43–9 | 39–5 | +0 |
