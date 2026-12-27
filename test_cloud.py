"""Offline checks. No network, controller deployment or hardware."""

import unittest

from cloud.build import source
from cloud.decode import decode, parse
from players import PLAYERS


class Cloud(unittest.TestCase):
    def setUp(self):
        self.line = "LEAGUE_ROW 160 " + ",".join(["0:3000:0:"] * 42) + " 8.5"

    def test_controls(self):
        code = source(160, 161)
        compile(code, "controller", "exec")
        self.assertIn("START_ID=160\nSTOP_ID=161", code)
        self.assertNotIn("sim.data", code)
        self.assertNotIn("CYBERWAVE_API_KEY", code)

    def test_decoding(self):
        data = decode([self.line], 160, 161)
        self.assertEqual(
            {(l, r) for _, l, r, *_ in data},
            {(l, r) for l in PLAYERS for r in PLAYERS if l != r},
        )
        self.assertEqual(
            data[:2],
            [
                (160, "Static", "Follower", 0, 3000, 0, ""),
                (160, "Follower", "Static", 0, 3000, 0, ""),
            ],
        )
        with self.assertRaises(ValueError):
            decode([self.line] * 2, 160, 162)
        with self.assertRaises(ValueError):
            decode([self.line], 160, 162)
        for bad in ["2:3000:0:", "0:12:0:", "1:5000:0:", "1:13:3:", "0:3000:0:bad", ""]:
            with self.assertRaises(ValueError):
                parse(self.line.replace("0:3000:0:", bad, 1))


class Editor(unittest.TestCase):
    def test_new_private_scene(self):
        from unittest.mock import patch
        from uuid import uuid4

        from cloud.create_scene import create

        workspace, env = str(uuid4()), str(uuid4())
        twins = {}

        def request(route, body=None, **kwargs):
            if route == "environments":
                self.assertEqual(body["visibility"], "private")
                return {
                    "workspace_uuid": workspace,
                    "uuid": env,
                    "visibility": "private",
                }
            if route == "twins":
                self.assertEqual(body["environment_uuid"], env)
                if "Wrist" in body["name"]:
                    self.assertIn(body["attach_to_twin_uuid"], twins)
                twin = str(uuid4())
                twins[twin] = body
                return {"uuid": twin, **body}
            if route.startswith("twins/"):
                twin = twins[route.split("/")[1]]
                if body:
                    self.assertTrue(body["as_home_position"])
                    self.assertEqual(kwargs["method"], "PUT")
                    twin["joint_states"] = {
                        k: v["position"] for k, v in body["joint_states"].items()
                    }
                return twin
            if route.endswith("primitive-textures"):
                self.assertIn(b"image/png", body)
                return {"attachment_id": "ice"}
            self.assertEqual(route, f"environments/{env}/procedural-primitives/bulk")
            parts = body["procedural_primitives"]
            self.assertEqual(len(parts), 23)
            self.assertEqual(sum("attach_to" in row for row in parts), 10)
            for row in parts:
                if "attach_to" in row:
                    self.assertIn(row["attach_to"]["twin_uuid"], twins)
            return body

        with patch("builtins.print"):
            result = create(workspace, "mock", request)
        self.assertEqual(len(result["twins"]), 6)


class HostedLogs(unittest.TestCase):
    def test_ignore_prior_workload(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from uuid import uuid4

        from cloud.submit import collect

        row = "LEAGUE_ROW 160 " + ",".join(["0:3000:0:"] * 42) + " 7.42"
        sessions = [
            {"controller_policy_uuid": "test", "phase": "running", "uuid": str(uuid4())}
        ]
        logs = {"content": "prior " + row.replace("7.42", "6.00") + "\ncurrent " + row}
        with (
            TemporaryDirectory() as tmp,
            patch("cloud.submit.api", side_effect=[sessions, logs]),
            patch("builtins.print", wraps=print),
        ):
            collect(Path(tmp), "simulation", "test", 160, 161, "sim", "current")
            self.assertEqual((Path(tmp) / "rows.log").read_text().strip(), row)
