# Ricochet RL | Magnitude of the advantage

A goal ends a rally. A timeout counts as a draw. Net goals per 100 valid rallies include draws in the denominator. The 95% intervals describe each opponent separately. They use 20,000 bootstrap resamples of whole valid starts, preserving both seats. Use the [adjusted tests](README.md) for the nine-opponent conclusion.

The first seat receives the initial serve or starts near a stationary puck. The second seat defends the opposite end. Seat columns show wins minus losses. These splits are descriptive.

| Opponent | Valid rallies | Draws | First seat | Second seat | Net per 100 | 95% interval | Pass |
|:---|---:|---:|---:|---:|---:|---:|:---|
| Static | 3,994 | 74.2% | +392 | +598 | +24.79 | +23.44 to +26.16 | Yes |
| Follower | 2,574 | 76.8% | +170 | +230 | +15.54 | +13.75 to +17.33 | Yes |
| Predictor | 3,496 | 94.2% | +19 | +37 | +1.60 | +0.80 to +2.40 | Yes |
| Striker | 3,478 | 94.1% | +28 | +25 | +1.52 | +0.75 to +2.33 | Yes |
| Sniper | 3,470 | 93.5% | +44 | +23 | +1.93 | +1.10 to +2.80 | Yes |
| PlannerPro | 3,486 | 91.3% | +55 | +75 | +3.73 | +2.78 to +4.68 | Yes |
| Punch | 3,364 | 92.0% | +43 | +55 | +2.91 | +1.96 to +3.86 | Yes |
| Pilot | 3,982 | 96.6% | +2 | +24 | +0.65 | +0.10 to +1.21 | Yes |
| Attack | 3,980 | 96.3% | -4 | +17 | +0.33 | -0.23 to +0.88 | No |

8 of 9 comparisons met the [frozen criterion](../../RICOCHET.md).
