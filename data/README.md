# Measurements and footage

All tables contain numeric measurements and controller events. No device access is required. Rink coordinates span 800 by 480 units. The origin is at the far corner of the robot end, x increases toward the opponent and y increases across the field toward the near rail. The simulated scale is 0.6 mm per unit. Pan is in degrees.

| File | Source and fields |
|---|---|
| sweep.csv | Earlier rail sweep. Elapsed seconds, pan interpolated 50 ms before the camera sample, detected mallet centre x and y. The fit tests both rotation signs and rejects large residuals. |
| pan.csv | Game 18:03:56 on 2026-12-27, before the grip loss event at 51.99 s. Elapsed seconds, encoder reading, pan target, mode and the old simulator prediction. This check isolates pan motion by holding the virtual puck at midfield and omitting the forward stroke. |
| game.jsonl | Game 18:12:09 on 2026-12-27. The first row contains the fitted arc, sign and limits. Each subsequent row has elapsed time t, puck centre p or null, pan, target and a boolean punch command. A command does not guarantee contact. |

## How the film relates to the data

The sweep in the film was recorded separately at 18:15:46. The arc overlay follows that session's fit. Camera registration changes between sessions, so the earlier sweep CSV is an independent example. The tournament uses the frozen [18:03:56 registration](../scene/rink_180356.json).

The split-screen motor check compares samples 1269 through 1322 of the pan trace at 0.6×. The aggregate error uses all 1,549 samples. The second virtual robot is idle in this check. The original game used a longer experimental stroke. The later human match uses a 15 mm stroke.

The simulation montage uses starts 74, 121, 45, 138, 98 and 103 from [games.csv](../games.csv). Each replay was checked against the recorded score, elapsed time and pulse count. The observer camera, lighting, table color and puck trail are presentation effects.

The paired camera sequences from the 15 mm game start at frames 694, 3150, 2989 and 3499 (zero-based, 30 fps). Frame 2989 starts the half-speed replay. Both views use matching frame indices. The on-screen counter shows the measured pan. No manual reset is part of the selected rallies.
