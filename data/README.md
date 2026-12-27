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

## Camera sample in v2

[vision/top.mp4](vision/top.mp4) contains only the first eight seconds of real overhead play shown in the public film, frames 694–933 of the 18:12:09 game. It is a 640 × 360, 30 fps, silent re-encode with the score strip masked. The reference is the first sample frame enlarged to 1280 × 720. The initial corner estimates use the later sweep's framing. These files are for offline use only.

`python play.py sample --player Punch` uses the encoder pan and timestamps at those exact frame indices. It does not use logged puck positions to make decisions. On the development Mac, OpenCV returned a mallet center in 239/240 frames and a puck center in 232/240. Of the 231 frames with a puck center in both sources, the median difference from the original detector log was 1.06 rink units and 12 differed by more than 35 units (one puck radius). These are cross-checks against a prior detector, not labeled ground truth. Compression, registration, lighting and hands can affect results. The code does not need raw footage from the full game.
