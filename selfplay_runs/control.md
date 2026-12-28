# What changes when the network chooses?

Use the same side-swapped starts, movement limits, available plays and physics in both runs. The control always picks the direct block with a guarded pulse and the long lateral run-up. Compare only starts with all four rallies valid. Positive differences favour the network. Each paired start contributes one sign, with ties ignored in the exact two-sided test. These comparisons are exploratory.

| Opponent | Filter | Common starts | Learned W–L | Fixed W–L | Difference in margins | Better–worse starts | Raw p |
|:---|:---|---:|---:|---:|---:|---:|---:|
| PlannerPro | League | 517 | 28–16 | 23–26 | +15 | 25–10 | 0.01667 |
| Punch | League | 513 | 28–15 | 12–27 | +28 | 32–4 | 1.942e-06 |
| PlannerPro | At most 3 m/s | 482 | 22–5 | 16–12 | +13 | 21–8 | 0.02412 |
| Punch | At most 3 m/s | 478 | 22–3 | 8–8 | +19 | 23–4 | 0.0003107 |
