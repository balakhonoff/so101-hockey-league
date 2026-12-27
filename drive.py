"""Rate-limited SO-101 command server for the opt-in physical player.

Own the serial bus from one thread. All targets are bounded against the latest
encoder and the previous command. The camera publishes short-lived requests.
"""

import math
import time
from contextlib import contextmanager
from pathlib import Path
from threading import Event, Thread

from players import CFG
from stroke import offsets

PAN = "shoulder_pan"
STOP = Path("STOP")
MAX_SPEED = 90.0
LEAD = 3.0
TIMEOUT = 0.25


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


@contextmanager
def follower(port, name):
    # Never call robot.connect(): gameplay must not reconfigure or calibrate the motors.
    from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig

    arm = SO101Follower(
        SO101FollowerConfig(
            port=port, id=name, use_degrees=True, disable_torque_on_disconnect=False
        )
    )
    bus = arm.bus
    bus.connect()
    try:
        require(arm.is_calibrated, "Calibrate this follower with LeRobot first")
        require(
            all(
                bus.read("Operating_Mode", k, normalize=False) == 0 for k in bus.motors
            ),
            "Position mode required",
        )
        yield bus
    finally:
        bus.disconnect(disable_torque=False)


def state(bus, key):
    result = bus.sync_read(key, normalize=False)
    require(
        set(result) == set(bus.motors)
        and all(math.isfinite(x) for x in result.values()),
        "Incomplete motor telemetry",
    )
    return result


def health(bus, holding=True):
    expected = int(holding)
    require(
        all(x == expected for x in state(bus, "Torque_Enable").values()),
        "Unexpected torque state",
    )
    require(
        all(0 < x < 55 for x in state(bus, "Present_Temperature").values()),
        "Check motor temperatures",
    )
    require(
        all(abs(x) < 600 for x in state(bus, "Present_Load").values()),
        "Excessive motor load",
    )


def read(bus):
    measured = bus.sync_read("Present_Position")
    require(
        set(measured) == set(bus.motors)
        and all(math.isfinite(x) for x in measured.values()),
        "Incomplete encoders",
    )
    return measured


def hold_here(bus):
    """For a stationary, manually supported arm only. Never reuse a saved pose."""
    health(bus, False)
    raw = state(bus, "Present_Position")
    for k, x in raw.items():
        c = bus.calibration[k]
        require(c.range_min <= x <= c.range_max, "Position outside calibrated range")
    require(not STOP.exists(), "STOP present")
    bus.sync_write("Goal_Position", raw.copy(), normalize=False)
    require(state(bus, "Goal_Position") == raw, "Hold targets did not latch")
    now = state(bus, "Present_Position")
    require(
        all(abs(raw[k] - now[k]) <= 3 for k in raw) and not STOP.exists(),
        "Arm moved during setup",
    )
    bus.enable_torque()
    health(bus)


def within(bus, k):
    c = bus.calibration[k]
    return (c.range_max - c.range_min) * 180 / 4095 - 3


def step(previous, measured, goal, dt, speed):
    """Intersect the velocity and following-error envelopes. Never catch up after a pause."""
    require(
        all(math.isfinite(x) for x in (previous, measured, goal, dt, speed)),
        "Nonfinite command",
    )
    require(
        0 < speed <= MAX_SPEED and 0 <= dt <= 0.10, "Motor loop timing or speed fault"
    )
    amount = min(dt, 0.025) * speed
    lo = max(previous - amount, measured - LEAD)
    hi = min(previous + amount, measured + LEAD)
    require(lo <= hi, "External motion or tracking fault")
    return min(hi, max(lo, goal))


class Drive:
    def __init__(self, bus, lo, hi, speed, punch=False):
        self.bus = bus
        health(bus)
        self.pose = read(bus)
        self.pan = self.pose[PAN]
        limit = within(bus, PAN)
        require(
            -limit <= lo < hi <= limit and 30 <= hi - lo <= 70 and lo <= self.pan <= hi,
            "Invalid pan sector or starting pan",
        )
        require(0 < speed <= MAX_SPEED, "Invalid speed")
        self.lo, self.hi, self.speed = lo, hi, speed
        self.delta = offsets(self.pose) if punch else {}
        self.rest = {k: bus.read("Goal_Position", k) for k in self.delta}
        for k, motion in self.delta.items():
            require(
                abs(self.pose[k] - self.rest[k]) <= 2
                and max(abs(self.rest[k]), abs(self.rest[k] + motion))
                <= within(bus, k),
                "Stroke outside calibrated range",
            )
        self.last = {PAN: self.pan, **self.rest}
        self.request = None
        self.error = None
        self.quit = Event()
        self.thread = Thread(target=self.serve)
        self.last_pulse = -math.inf
        self.pulses = 0

    def set(self, stamp, target, pulse=False):
        if self.error:
            raise RuntimeError("Drive stopped") from self.error
        require(not self.quit.is_set() and not STOP.exists(), "Stop requested")
        require(
            math.isfinite(target) and self.lo <= target <= self.hi,
            "Target outside pan sector",
        )
        require(0 <= time.monotonic() - stamp < TIMEOUT, "Stale camera frame")
        if pulse:
            require(bool(self.delta), "Forward motion disabled")
            if stamp - self.last_pulse >= 0.45:
                self.last_pulse = stamp
        self.request = (stamp, target, self.last_pulse)
        if not self.thread.ident:
            self.thread.start()

    def serve(self):
        try:
            t0 = last = time.monotonic()
            next_check = t0
            anchor = self.pose.copy()
            fired = -math.inf
            while not self.quit.is_set():
                if time.monotonic() >= next_check:
                    health(self.bus)
                    next_check = time.monotonic() + 0.25
                pose = read(self.bus)
                self.pan = pose[PAN]
                stamp, target, pulse = self.request
                now = time.monotonic()
                require(now - stamp < TIMEOUT, "Camera watchdog expired")
                require(self.lo - 1 <= self.pan <= self.hi + 1, "Pan drift near rail")
                require(
                    all(
                        abs(pose[k] - self.pose[k]) <= 4
                        for k in self.pose
                        if k not in self.last
                    ),
                    "Wrist, grip or pose changed",
                )
                if now - t0 > 0.35:
                    for k in self.last:
                        require(
                            abs(self.last[k] - pose[k]) < 2.5
                            or abs(pose[k] - anchor[k]) > 0.4,
                            "Joint stalled",
                        )
                    anchor, t0 = pose.copy(), now
                if (
                    pulse > fired
                    and now - pulse < 0.07
                    and min(self.pan - self.lo, self.hi - self.pan) > 8
                ):
                    fired = pulse
                    self.pulses += 1
                out = now - fired < CFG["out"]
                goals = {
                    PAN: target,
                    **{k: self.rest[k] + dx * int(out) for k, dx in self.delta.items()},
                }
                values = {
                    k: step(
                        self.last[k],
                        pose[k],
                        x,
                        now - last,
                        self.speed if k == PAN else MAX_SPEED,
                    )
                    for k, x in goals.items()
                }
                require(
                    self.lo <= values[PAN] <= self.hi and not STOP.exists(),
                    "Stop or pan limit",
                )
                if self.quit.is_set():
                    break
                self.bus.sync_write("Goal_Position", values.copy())
                self.last = values
                last = now
                self.quit.wait(0.006)
        except Exception as exc:
            self.error = exc
        finally:
            self.quit.set()
            try:
                pose = read(self.bus)
                require(
                    all(abs(pose[k]) <= within(self.bus, k) + 3 for k in self.last),
                    "Invalid hold position",
                )
                self.bus.sync_write("Goal_Position", {k: pose[k] for k in self.last})
            except Exception as exc:
                self.error = exc

    def __enter__(self):
        return self

    def __exit__(self, kind, value, traceback):
        self.quit.set()
        if self.thread.ident:
            self.thread.join()
        if self.error:
            raise RuntimeError(f"Drive stopped: {self.error}") from self.error
