"""No device access. All serial transactions use an in-memory fake."""

import io
import math
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from drive import PAN, Drive, hold_here, step
from players import PLAYERS, Arc
from stroke import CHAIN, PAIR, offsets, reach

try:
    import cv2
except ImportError:
    cv2 = None

HOME = dict(
    zip(CHAIN[:5], (-8.41, -4.78211964, -17.81788036, 94.9, -105.71), strict=True),
    gripper=15.0,
)


class FakeBus:
    def __init__(self):
        self.pose = HOME.copy()
        self.motors = list(self.pose)
        self.calibration = {
            k: SimpleNamespace(range_min=0, range_max=4095) for k in self.pose
        }
        self.writes = []
        self.torque = 1
        self.temp = 30
        self.load = 20
        self.raw = {k: 2022 for k in self.pose}

    def sync_read(self, key, normalize=True):
        if key == "Present_Position":
            return self.pose.copy() if normalize else self.raw.copy()
        if key == "Goal_Position":
            return self.writes[-1].copy()
        return dict.fromkeys(
            self.pose,
            {
                "Torque_Enable": self.torque,
                "Present_Temperature": self.temp,
                "Present_Load": self.load,
            }[key],
        )

    def read(self, key, k):
        assert key == "Goal_Position"
        return self.pose[k]

    def sync_write(self, key, x, normalize=True):
        assert key == "Goal_Position"
        self.writes.append(x.copy())
        if normalize:
            self.pose.update(x)

    def enable_torque(self):
        self.torque = 1


class Guard(unittest.TestCase):
    def test_motion_bound(self):
        self.assertAlmostEqual(step(0, 0, 45, 0.01, 90), 0.9)
        self.assertLessEqual(step(2.9, 0, 30, 0.01, 90), 3)
        for bad in [
            (0, 0, 90, 0.25, 10),
            (0, 0, math.nan, 0.02, 20),
            (0, 6, 10, 0.02, 40),
        ]:
            with self.assertRaises(RuntimeError):
                step(*bad)

    def test_hold_only_current_position(self):
        bus = FakeBus()
        with self.assertRaises(RuntimeError):
            hold_here(bus)
        self.assertFalse(bus.writes)
        bus.torque = 0
        hold_here(bus)
        self.assertEqual(bus.writes, [bus.raw])
        self.assertEqual(bus.torque, 1)

    def test_preflight(self):
        bus = FakeBus()
        for name, value in (("torque", 0), ("temp", 60), ("load", 750)):
            with patch.object(bus, name, value), self.assertRaises(RuntimeError):
                Drive(bus, -30, 15, 15)
        with self.assertRaises(RuntimeError):
            Drive(bus, 1, 50, 10)
        with Drive(bus, -30, 15, 15) as m:
            for stamp, t, pulse in [
                (time.monotonic() - 1, 0, False),
                (time.monotonic(), 42, False),
                (time.monotonic(), 0, True),
            ]:
                with self.assertRaises(RuntimeError):
                    m.set(stamp, t, pulse)
        self.assertFalse(bus.writes)

    def test_pan_only_and_watchdog(self):
        bus = FakeBus()
        with self.assertRaisesRegex(RuntimeError, "watchdog"):
            with Drive(bus, -30, 15, 30) as motor:
                motor.set(time.monotonic(), 4)
                self.assertTrue(motor.quit.wait(2))
        self.assertGreater(len(bus.writes), 1)
        self.assertTrue(all(set(x) == {PAN} for x in bus.writes))
        self.assertAlmostEqual(bus.pose[PAN], bus.writes[-1][PAN])

    def test_punch_kinematics(self):
        move = offsets(HOME)
        np.testing.assert_allclose(
            list(move.values()), [6.787266, -7.772452], atol=1e-5
        )
        end = {**HOME, **{k: HOME[k] + dx for k, dx in move.items()}}
        np.testing.assert_allclose(reach(end) - reach(HOME), [15, 0], atol=1e-6)
        bus = FakeBus()
        with Drive(bus, -30, 15, 30, True) as motor:
            t = time.monotonic()
            motor.set(t, HOME[PAN], True)
            for _ in range(22):
                time.sleep(0.02)
                motor.set(time.monotonic(), HOME[PAN])
        self.assertEqual(motor.pulses, 1)
        self.assertTrue(all(set(row) == {PAN, *PAIR} for row in bus.writes))
        for k in PAIR:
            self.assertAlmostEqual(HOME[k], bus.pose[k])


@unittest.skipIf(cv2 is None, "Optional robot dependencies")
class Vision(unittest.TestCase):
    def test_sample(self):
        import play

        cv2.setNumThreads(1)
        with (
            patch("drive.follower", side_effect=AssertionError),
            patch("play.follower", side_effect=AssertionError),
        ):
            rows = play.sample("Punch", save=False)
        self.assertEqual(len(rows), 240)
        self.assertGreater(sum(r["puck"] is not None for r in rows), 200)
        self.assertGreater(sum(r["bat"] is not None for r in rows), 210)
        self.assertTrue(all(math.isfinite(r["target"]) for r in rows))

    def test_cli(self):
        from play import parser

        with patch("sys.stderr", io.StringIO()):
            for cmd in ("match", "hold", "sweep"):
                with self.assertRaises(SystemExit):
                    parser().parse_args([cmd, "--port", "unused", "--robot-id", "demo"])
        for name in PLAYERS:
            self.assertEqual(
                parser().parse_args(["sample", "--player", name]).player, name
            )

    def test_sweep(self):
        from play import calibrated

        _, pan, x, y = np.loadtxt(
            Path(__file__).parent / "data/sweep.csv", delimiter=",", skiprows=1
        ).T
        c = calibrated(np.c_[pan, x, y], min(pan) + 2.5, max(pan) - 2.5)
        self.assertLess(c["error"], 7)
        arc = Arc(c["q"], c["sign"], *c["limits"])
        self.assertTrue(arc.lo < arc.pan_of_y(240) < arc.hi)
        with self.assertRaises(RuntimeError):
            calibrated(np.c_[pan, x, y], -60, 20)
