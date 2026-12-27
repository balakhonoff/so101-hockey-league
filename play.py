"""Offline vision sample, per-rig registration and opt-in physical hockey."""

import argparse
import hashlib
import json
import queue
import threading
import time
from pathlib import Path

import cv2
import numpy as np

from drive import PAN, STOP, Drive, follower, hold_here, read, require
from fitting import fit_samples
from players import PLAYERS, Y0, Y1, Arc, L, W
from vision import View, check_corners

ROOT = Path(__file__).parent
LOCAL = Path(".local")
RIG = LOCAL / "rig"
SAMPLE = ROOT / "data" / "vision"


class Camera:
    """Keep a single latest frame. Only explicit camera subcommands create this object."""

    def __init__(self, index):
        self.index = index
        self.stop = threading.Event()
        self.frames = queue.Queue(1)
        self.worker = threading.Thread(target=self.produce, daemon=True)

    def produce(self):
        source = cv2.VideoCapture(self.index)
        try:
            for prop, value in ((3, 1280), (4, 720), (5, 30)):
                source.set(prop, value)
            while not self.stop.is_set():
                ok, img = source.read()
                stamp = time.monotonic()
                if not ok:
                    break
                if self.frames.full():
                    try:
                        self.frames.get_nowait()
                    except queue.Empty:
                        pass
                self.frames.put((stamp, img))
        finally:
            source.release()

    def get(self):
        try:
            stamp, frame = self.frames.get(timeout=0.25)
        except queue.Empty:
            raise RuntimeError("Camera stopped") from None
        require(frame.shape == (720, 1280, 3), "Camera must deliver 1280x720")
        require(time.monotonic() - stamp < 0.20, "Camera frames are stale")
        return stamp, frame

    def __enter__(self):
        self.worker.start()
        try:
            end = time.monotonic() + 5
            while (
                self.frames.empty()
                and self.worker.is_alive()
                and time.monotonic() < end
            ):
                time.sleep(0.05)
            for _ in range(12):
                self.get()
            return self
        except BaseException:
            self.close()
            raise

    def close(self):
        self.stop.set()
        self.worker.join(timeout=0.5)

    def __exit__(self, *args):
        self.close()


def annotate(frame, view, bat, puck, arc=None):
    img = cv2.warpPerspective(frame, view.M, (L, W))
    if arc is not None:
        cv2.polylines(img, [np.int32(np.c_[arc.xs, arc.ys])], False, (250, 240, 50), 2)
    for point, r, color in [(bat, 50, (160, 80, 255)), (puck, 35, (40, 255, 40))]:
        if point is not None:
            xy = tuple(np.rint(point).astype(int))
            cv2.circle(img, xy, r, color, 2)
            cv2.drawMarker(img, xy, color, cv2.MARKER_CROSS, 15, 2)
    return img


def detect(view, frame, arc=None, pan=None):
    hsv = view.hsv(frame)
    bat = view.striker(hsv, 50)
    mask = (arc.q[:2], np.array(arc.xy(pan))) if arc is not None else None
    return bat, view.puck(hsv, mask, 35)


def sample(player, save=True):
    """Use recorded encoder angles as input. No counterfactual closed-loop claims."""
    with (ROOT / "data/game.jsonl").open() as f:
        meta = json.loads(next(f))
        game = [json.loads(row) for row in f][694:934]
    arc = Arc(meta["q"], meta["sign"], *meta["limits"])
    brain = PLAYERS[player](arc, 35, 50)
    cap = cv2.VideoCapture(str(SAMPLE / "top.mp4"))
    log = []
    try:
        for i, row in enumerate(game):
            ok, frame = cap.read()
            require(ok, "Missing sample frame")
            frame = cv2.resize(frame, (1280, 720))
            if not i:
                view = View(frame, SAMPLE)
            pan = row["pan"]
            bat, puck = detect(view, frame, arc, pan)
            target = brain.update(row["t"], puck, pan)
            log.append(
                {
                    "frame": 694 + i,
                    "bat": bat,
                    "puck": puck,
                    "pan": pan,
                    "target": float(target),
                    "punch": bool(brain.hit and brain.hit.get("punch")),
                }
            )
            if not i and save:
                cv2.imwrite(
                    str(LOCAL / "sample.jpg"), annotate(frame, view, bat, puck, arc)
                )
    finally:
        cap.release()
    if save:
        paired = [
            np.linalg.norm(np.subtract(r["puck"], old["p"]))
            for r, old in zip(log, game, strict=True)
            if r["puck"] and old["p"]
        ]
        if paired:
            print(
                f"Against the contemporaneous detector log ({len(paired)} shared detections): median distance {np.median(paired):.2f} rink units, {sum(x > 35 for x in paired)} over one puck radius."
            )
        path = LOCAL / f"sample-{player}.jsonl"
        path.write_text("".join(json.dumps(item) + "\n" for item in log))
        print(
            f"{player}: {len(log)} frames, {sum(bool(r['bat']) for r in log)} mallet detections, {sum(bool(r['puck']) for r in log)} puck detections. See {path} and .local/sample.jpg"
        )
    return log


def registration():
    return hashlib.sha256(
        (RIG / "ref.jpg").read_bytes() + (RIG / "ref.json").read_bytes()
    ).hexdigest()


def calibrated(samples, lo, hi):
    require(len(samples) >= 60, "Too few mallet detections")
    pans, x, y = np.asarray(samples).T
    err, sign, q, used = fit_samples(pans, x, y)
    require(
        err <= 12
        and used >= 60
        and min(pans) <= lo + 2
        and max(pans) >= hi - 2
        and np.ptp(pans) >= 30,
        "Repeat the sweep after checking the mount and red tracking",
    )
    limits = [lo + 1.5, hi - 1.5]
    arc = Arc(q, sign, *limits)
    require(
        arc._y[0] >= Y0 + 50
        and arc._y[-1] <= Y1 - 50
        and min(arc.xs) > 50
        and max(arc.xs) < L * 0.4
        and 200 <= arc.radius <= 550
        and np.all(np.diff(arc.ys) * sign > 0),
        "Arc does not stay inside the home sector",
    )
    return {
        "limits": limits,
        "q": q.tolist(),
        "sign": sign,
        "error": float(err),
        "used": used,
    }


def sweep(args, cam, view, bus):
    lo, hi = args.sector
    (RIG / "arc.json").unlink(missing_ok=True)
    samples = []
    start = time.monotonic()
    with Drive(bus, lo, hi, 7) as motor:
        home = motor.pan
        require(lo + 3 <= home <= hi - 3, "Begin inside the sector near the middle")
        prior = None
        last_change = start
        for target in [lo, hi, home]:
            while True:
                stamp, frame = cam.get()
                pan = motor.pan
                if prior is None or not np.array_equal(frame, prior):
                    last_change = stamp
                require(stamp - last_change < 0.15, "Frozen camera")
                prior = frame
                bat, _ = detect(view, frame)
                require(
                    bat is not None and 45 < bat[0] < 320 and 54 < bat[1] < 427,
                    "Red mallet missing or too close to rail",
                )
                require(time.monotonic() - start < 50, "Sweep timeout")
                samples.append((pan, *bat))
                motor.set(stamp, target)
                if abs(pan - target) < 0.8:
                    break
    cal = calibrated(samples, lo, hi)
    cal.update(
        pose=motor.pose,
        registration=registration(),
        robot=args.robot_id,
        camera=args.camera,
    )
    arc = Arc(cal["q"], cal["sign"], *cal["limits"])
    cv2.imwrite(str(LOCAL / "arc.jpg"), annotate(frame, view, bat, None, arc))
    np.savetxt(LOCAL / "sweep.csv", samples, delimiter=",", header="pan,x,y")
    (RIG / "arc.json").write_text(json.dumps(cal, indent=2))
    print(
        f"Fit from {cal['used']} samples, median error {cal['error']:.2f} rink units. Check .local/arc.jpg before playing."
    )


def check_arc(cal, args, pose):
    require(
        cal["registration"] == registration()
        and cal["robot"] == args.robot_id
        and cal["camera"] == args.camera,
        "Setup changed. Recalibrate.",
    )
    require(
        set(pose) == set(cal["pose"])
        and all(abs(v - cal["pose"][k]) <= 3 for k, v in pose.items() if k != PAN),
        "Grip or starting pose changed. Recalibrate.",
    )
    arc = Arc(cal["q"], cal["sign"], *cal["limits"])
    require(arc.lo <= pose[PAN] <= arc.hi, "Start inside the calibrated sector")
    return arc


def match(args, cam, view, bus):
    arc = check_arc(json.loads((RIG / "arc.json").read_text()), args, read(bus))
    brain = PLAYERS[args.player](arc, 35, 50)
    logfile = LOCAL / f"{args.player}-{time.time_ns()}.jsonl"
    with (
        logfile.open("x") as out,
        Drive(bus, arc.lo, arc.hi, args.speed, args.stroke) as motor,
    ):
        start = time.monotonic()
        seen = start
        prior = None
        last_change = start
        last_check = start
        consistent = False
        while time.monotonic() - start < args.seconds:
            stamp, frame = cam.get()
            if prior is None or not np.array_equal(frame, prior):
                last_change = stamp
            require(stamp - last_change < 0.15, "Camera image frozen")
            prior = frame
            pan = motor.pan
            bat, puck = detect(view, frame, arc, pan)
            if bat is not None:
                drift = np.linalg.norm(np.asarray(bat) - arc.xy(pan))
                require(
                    drift < (75 if args.stroke else 55)
                    and 45 < bat[0] < 320
                    and 53 < bat[1] < 428,
                    "Check grip, registration or rail clearance",
                )
                if not consistent:
                    require(drift < 22, "Mallet is off the calibrated arc")
                consistent = True
                seen = stamp
            require(consistent and stamp - seen < 0.15, "Mallet tracking lost")
            t = stamp - start
            target = brain.update(t, puck, pan)
            pulse = bool(
                args.stroke and bat is not None and brain.hit and brain.hit.get("punch")
            )
            motor.set(stamp, target, pulse)
            out.write(
                json.dumps(
                    {
                        "t": t,
                        "pan": pan,
                        "target": float(target),
                        "p": puck,
                        "bat": bat,
                        "pulse_request": pulse,
                    }
                )
                + "\n"
            )
            if stamp - last_check >= 1:
                last_check = stamp
                print(
                    f"{t:.1f}s  {brain.mode}  pan {pan:.1f}  target {target:.1f}  strokes {motor.pulses}",
                    flush=True,
                )
    print("Log:", logfile)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    for name in (
        "sample",
        "reference",
        "corners",
        "preview",
        "read",
        "hold",
        "sweep",
        "match",
    ):
        s = sub.add_parser(name)
        if name in ("sample", "match"):
            s.add_argument("--player", choices=PLAYERS, default="Predictor")
        if name in ("reference", "preview", "sweep", "match"):
            s.add_argument("--camera", type=int, required=True)
        if name in ("read", "hold", "sweep", "match"):
            s.add_argument("--port", required=True)
            s.add_argument("--robot-id", required=True)
        if name in ("hold", "sweep", "match"):
            s.add_argument("--enable-motion", action="store_true", required=True)
        if name == "corners":
            s.add_argument("points", type=float, nargs=8)
        if name == "sweep":
            s.add_argument(
                "--sector", type=float, nargs=2, required=True, metavar=("LOW", "HIGH")
            )
        if name == "match":
            s.add_argument(
                "--stroke",
                action="store_true",
                help="Enable lift and elbow motion for Punch",
            )
            s.add_argument(
                "--seconds",
                type=int,
                choices=range(1, 121),
                default=15,
                metavar="1..120",
            )
            s.add_argument(
                "--speed", type=int, choices=range(1, 91), default=30, metavar="1..90"
            )
    return p


def main():
    args = parser().parse_args()
    cv2.setNumThreads(1)
    RIG.mkdir(exist_ok=True, parents=True)
    if args.action == "sample":
        return sample(args.player)
    if args.action == "corners":
        p = np.asarray(args.points).reshape(4, 2)
        check_corners(p)
        require((RIG / "ref.jpg").exists(), "Capture a reference first")
        (RIG / "ref.json").write_text(json.dumps({"corners": p.tolist()}))
        return
    if args.action == "match":
        require(
            args.player == "Punch" or not args.stroke, "Stroke belongs to Punch only"
        )
        if args.player == "Punch" and not args.stroke:
            print("Punch in pan-only mode. Forward motion disabled.")
    if args.action in ("read", "hold"):
        if args.action == "hold":
            require(not STOP.exists(), "STOP present")
        with follower(args.port, args.robot_id) as bus:
            if args.action == "hold":
                hold_here(bus)
            print(read(bus))
        return
    require(args.camera >= 0, "Supply an explicit camera index")
    if args.action in ("sweep", "match"):
        require(not STOP.exists(), "STOP present")
    with Camera(args.camera) as cam:
        frame = cam.get()[1]
        if args.action == "reference":
            require(
                cv2.imwrite(str(RIG / "ref.jpg"), frame), "Failed to save reference"
            )
            for file in ("ref.json", "arc.json"):
                (RIG / file).unlink(missing_ok=True)
            print("Load .local/rig/ref.jpg in corners.html")
            return
        view = View(frame, RIG)
        if args.action == "preview":
            bat, puck = detect(view, frame)
            cv2.imwrite(str(LOCAL / "preview.jpg"), annotate(frame, view, bat, puck))
            print(
                f"Registration {view.match:.3f}, red {bat}, yellow {puck}. Check .local/preview.jpg"
            )
            return
        with follower(args.port, args.robot_id) as bus:
            if args.action == "sweep":
                sweep(args, cam, view, bus)
            else:
                match(args, cam, view, bus)


if __name__ == "__main__":
    main()
