# Playing against Ricochet RL on the real SO-101

I liked playing against this one. It felt a little smarter than my old bot, especially on defense. The forward jab barely showed up, so what I really enjoyed was trying to get the puck past it.

The fun part for me was taking the same [network](../attack/net-3.npz) and [planner](../../ricochet.py) I had tested in MuJoCo and playing against them on my own table. I recalibrated the rink and tuned how the arm followed commands. **I never retrained the policy.**

[Simulation results](../../RICOCHET.md) · [Training](../../SELFPLAY.md) · [Real observations](round.jsonl) · [Replay code](../../ricochet_real.py)

## What happened in 151 seconds

A Logitech C920 watched the rink at 1280 × 720. The client used the yellow puck position, measured base angle and elapsed time to decide where to move. It checked the red striker against the calibrated arc. I used the wrist camera to check the grip before play.

| Final round, 29 December 2026 | From the log |
|---|---:|
| Time against a human, until I stopped play | 151.01 s |
| Control loop | 4,488 frames at 29.71 Hz |
| Puck detected | 2,531 frames (56.4%) |
| Red striker consistent with the arc | 4,371 frames (97.4%) |
| Base rotation speed, 99.5th percentile | 134.2°/s |
| Forward stroke requested / started | 10 / 2 |

The planner considered a different intercept 139 times and chose it 87 times in replay. That gives me something to look at when I wonder why this version felt different. A changed target alone cannot tell me whether the robot made a save.

### Where did the jab go?

The network could allow a 15 mm jab. The motor controller also needed the arm to be lined up. The new target had to be within 3° of measured pan and the previous command within 1.5°. During a fast sideways move the previous command often ran ahead. Only two requests got through, at about 13.9 and 21.8 seconds. Both reached the full commanded fraction and returned. The log cannot tell us how far the striker physically travelled or whether either jab hit the puck.

### Getting the arm up to speed

After I moved the table, I measured the arc twice. A short sweep inside the rails and the rail calibration agreed within 4 mm over their common range. Using the short sweep alone applied the edge margin twice. Combining its pose and camera registration with the rail measurements restored the same lateral target range used in training.

| Run | Duration | What happened |
|---|---:|---|
| Camera and policy only | 10.0 s | No commands sent |
| Lateral motion | 2.4 s | Pan command limit |
| First stroke-enabled trial | 3.5 s | Pan tracking limit |
| Slower trial | 22.4 s | Too slow to play comfortably |
| Faster trial | 15.1 s | Gap between camera frames |
| Final game | 151.0 s | I stopped the game |

Between trials I adjusted motor gains, command lead and how the client handled tracking and camera delays. The final client ran through a 30 Hz HTTP controller. The earlier scripted Punch game used a faster direct motor loop and a different table position. My impression of the defense is personal. For a head-to-head hardware comparison I would alternate the two policies on the same table and motor loop, with a human keeping score. The automatic counter reported 1–7 from the robot's perspective and I didn't verify it.

## Replay my game without a robot

From the repository root, use Python 3.12 and a C++17 compiler. This replay needs only NumPy and the native planner. The full simulation suite also requires MuJoCo from the root requirements file.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install numpy==2.2.6
mkdir -p .local
c++ -std=c++17 -O3 -shared -fPIC intercept.cpp -o .local/intercept.so
python ricochet_real.py
```

The first line of [round.jsonl](round.jsonl) contains the fitted arc. Each subsequent row contains elapsed seconds (`t`), the puck centre on the 800 × 480 rink or null (`p`), measured pan in degrees (`pan`), tracking status (`visible`), logged pan target, stroke request (`pulse`) and commanded stroke fraction. The trace contains no camera images or device identifiers.

The replay feeds only time, puck and measured pan to the controller. On my Mac, all 4,371 tracked targets matched the log and all stroke request flags agreed. On the other 117 frames, the live wrapper substituted a hold, so those targets are excluded. The replay counts stroke starts from the recorded commands. It doesn't simulate what a different move would have done to the puck.

This release includes the policy, training, simulation and hardware replay. The custom server used in this session is separate. The public [physical player](../../ROBOT.md) still offers the original seven scripted opponents.
