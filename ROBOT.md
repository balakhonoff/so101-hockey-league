# Play against your SO-101

This is an experimental port of the physical hockey player. The video shows the original development rig. The public port has been checked on recorded frames, encoder logs and a simulated serial bus. **It has not been commissioned on a physical arm.** Treat the first session as hardware bring-up with an experienced operator, clear of people. Test one step at a time.

## What you need

| Part | Reference build |
|---|---|
| Arm | LeRobot SO-101 follower, six STS3215 servos with standard IDs, USB serial interface, matching power supply and a rigid base clamp. No leader is needed for gameplay. |
| Vision | Logitech C920 fixed off the long side, 1280 × 720 at 30 fps. Fit the entire playing surface in frame, robot goal on the left. The wrist camera is optional and only filmed the demo. Do not rotate or mirror the input. |
| Rink | Approximately 480 × 288 mm of white playing surface, orange lines and circles, roughly 180 mm goal openings. The registration uses these markings. Use the same aspect ratio and a steady, diffuse light. |
| Pieces | Bright yellow puck approximately 42 mm across, red robot mallet approximately 60 mm across, blue opponent mallet. No red sleeves or other yellow objects in the field. |
| Mount | Align the pan axis behind the goal. With the mallet upright and flat against the surface, shoulder pan alone must sweep the goal without lifting, catching or dragging. Raise the table on a rigid support if needed. |

Dimensions are estimates from the 800 × 480 rink map at 0.6 mm/unit. The code assumes a puck radius of 35 and mallet radius of 50 rink units. Different colors, markings, scale or viewpoint can require changes to [vision.py](vision.py). The simulation's calibrated angles are specific to one rig.

## Try the real detector without hardware

From the repository root in a Python 3.12 environment use

```sh
python -m pip install -r requirements-robot.txt
python play.py sample --player Punch
python -m unittest test_rig
```

This reads the eight-second [overhead sample](data/vision/top.mp4), estimates puck and mallet positions and computes commands using the recorded pan angles. Open `.local/sample.jpg` and `.local/sample-Punch.jsonl`. The arc is cyan, the mallet pink and the puck green. Try any of the seven strategy names. A replay cannot tell who would have won with a different policy.

## Prepare the rig

- Keep an immediate physical power disconnect accessible. Support the arm before removing power. Keep fingers away from the joints, gripper, mallet and both ends of the sweep. Keep the human player outside the robot's full reach. A lost mallet is a projectile hazard. Use a barrier and stop if the grip moves.
- Close teleoperation, arm servers and camera apps first. The player owns one serial port and one camera. A second process can interfere with control.
- Follow the [official LeRobot SO-101 instructions](https://huggingface.co/docs/lerobot/main/en/so101) for wiring, motor IDs and initial calibration away from the table. Use the same robot ID and calibration on every run. Skip motor calibration if it is already correct. The rink sweep is a separate step.
- Set shell variables for your own port, follower ID and overhead camera index. For example, `export PORT=/dev/ttyACM0 ROBOT_ID=hockey CAM=0`. Verify the port and camera. The following command reads encoders without enabling torque.

```sh
python play.py read --port "$PORT" --robot-id "$ROBOT_ID"
```

If calibration does not match, stop here. For a new follower the LeRobot calibration command is `lerobot-calibrate --robot.type=so101_follower --robot.port="$PORT" --robot.id="$ROBOT_ID"`. Follow the prompts on a supported setup, clear of obstacles.

## Register the camera

1. Capture an unobstructed reference. Run `python play.py reference --camera "$CAM"`. A new reference replaces the previous local registration.
2. Open [corners.html](corners.html) locally in a browser and select `.local/rig/ref.jpg`. Click the intersections of the inner playing edges in upper-left, lower-left, lower-right, upper-right order. Extend straight edges through the rounded corners. Run the generated command to save your four points.
3. Put the red mallet and yellow puck on the field. Run `python play.py preview --camera "$CAM"` and inspect `.local/preview.jpg`. The rink should be rectangular with centered markers. Repeat for several puck positions and near both rails. Keep the camera fixed. If colors, outlines or registration look wrong, correct them before enabling motion.

The detector matches SIFT features, refines the homography against orange line markings with ECC and finds colored regions in HSV space. It fits a circle to the visible red rim under the gripper. A match score below 0.70 or an implausible view aborts startup. The image check cannot certify physical clearance.

## Teach a safe playing sector

Keep the puck off the table for this stage. With torque off and the arm supported, establish a secure grip and a level playing pose. Manually check the entire pan arc, keeping the other joints fixed. Use the read command at both ends to record **two interior limits in degrees**, with ample clearance to the rails and goal. Do not use hard stops. Set `LOW` to the smaller value and `HIGH` to the larger one. The code expects a 30–70 degree sector covering at least half the rink width. If the rig cannot cover that range with clearance, change the mount.

Bring the arm to the middle. If all motors already hold this pose, skip the hold command. Otherwise, while safely supported and stationary with torque off, the following command latches the **current** encoder readings, checks them, then enables torque. Enabling torque can move the arm. If interrupted, verify the state of every motor.

```sh
python play.py hold --port "$PORT" --robot-id "$ROBOT_ID" --enable-motion
```

Check that the mallet stays flat, retained and clear. Clear the sweep area. The next command moves the pan joint at up to 7 degrees/s. It goes from the starting pose to the lower limit, then the upper limit, then back. It never searches for a rail by contact.

```sh
python play.py sweep --camera "$CAM" --port "$PORT" --robot-id "$ROBOT_ID" \
  --sector "${LOW:?Set the lower pan limit}" "${HIGH:?Set the upper pan limit}" --enable-motion
```

Check `.local/arc.jpg`, `.local/sweep.csv` and `.local/rig/arc.json`. The fit uses measured pan and image coordinates, tests both signs, rejects outliers and trims a further 1.5° at each end. Re-register and sweep again after moving the camera, table, arm base, grip or fixed joints. Never copy another setup's arc.

## Select an opponent

Start without a puck. Use a short Static trial, then Follower with slow, unobstructed test shots from outside the workspace. Only progress after verifying the hold, sweep, stop and return behavior. Keep hands off the field during motion. Use the opponent mallet from beyond the arm's reach.

```sh
python play.py match --camera "$CAM" --port "$PORT" --robot-id "$ROBOT_ID" \
  --player Static --speed 10 --seconds 5 --enable-motion
```

Change `--player` to `Follower`, `Predictor`, `Striker`, `Sniper`, `PlannerPro` or `Punch`. A new invocation switches strategy. Pan defaults to 30°/s and is capped at 90°/s. Games last 15 seconds by default, up to 120. Logs stay in `.local/`. The port uses the frozen policy decisions but a conservative motor server. The original research rig used higher gains and up to 24° pan lead. This build caps lead at 3°, leaves gains alone and can miss fast shots.

**Punch is pan-only by default.** A second explicit flag, `--stroke`, allows Punch to add lift and elbow motion for a nominal 15 mm outward stroke. This is the only policy that can move those joints. Validate the extra clearance, kinematics, retention and surface contact in a guarded setup before opting in. The [solver](stroke.py) estimates constant tool height, applies a 12° joint-offset ceiling and checks intermediate positions. Actual contact, tilt, grip strength and simultaneous motor response are unmeasured. The 22 mm experiment lost the mallet twice and is excluded.

## Stop and recover

Press Ctrl+C or create `STOP` in the directory where you launched the player with `touch STOP`. The command server requests a hold at measured angles, leaves torque on and closes its port. This also applies to a normal timeout. It does not drive to a rest pose. A stopped Punch can remain extended. Stay with the robot, support it and follow the hardware shutdown procedure. Remove the STOP file only after inspection and before deliberately restarting.

The software checks camera freshness, red tracking, pose drift, joint lag, torque, load and temperature. A missing yellow puck can be a goal or occlusion, so the selected strategy may still move. If a motor stalls, the grip shifts, the camera freezes or the port disconnects, use the physical cutoff as needed. A serial failure can prevent the hold command from reaching the arm. Software stops are not emergency stops.
