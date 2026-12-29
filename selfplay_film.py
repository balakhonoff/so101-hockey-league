"""Render example goals and a draw from a frozen agent evaluation at half speed."""

import argparse
import csv
import json
import subprocess
from collections import deque
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from attacking import Attacker
from league import ARC, PLAYERS, M, play
from rally_policy import Rally
from selfplay import load

W, H = 1280, 720
INK = "#081420"
WHITE = "#f4f8fc"
MINT = "#5ee8c9"
RED = "#ff6e72"
BLUE = "#7aaeff"


def net(r):
    return int(r["score"]) * (1 if r["left"] == "Agent" else -1)


def rival(r):
    return r["right"] if r["left"] == "Agent" else r["left"]


def choose(rows):
    # Never count a clip as evidence of overall performance. Show a miss too.
    blocked = {
        (r["seed"], rival(r))
        for r in rows
        if r["invalid"] or float(r["peak_mps"]) > 3.0
    }
    valid = [
        r
        for r in rows
        if (r["seed"], rival(r)) not in blocked
        and rival(r) not in ("Static", "Follower")
    ]
    selected = []
    for sign in [1, -1, 0, 1]:
        options = [
            r
            for r in valid
            if net(r) == sign and r["seed"] not in {x["seed"] for x in selected}
        ]
        if not options:
            continue

        def merit(r):
            return (
                1.0 * (int(r["agent_punches"]) > 0)
                + 0.6 * (rival(r) in ("PlannerPro", "Punch"))
                + 0.4 * (rival(r) not in [rival(x) for x in selected])
                + 0.7 * float(r["peak_mps"])
                + min(2.0, int(r["ms"]) / 1000.0)
            )

        selected.append(max(options, key=merit))
    return selected


def simulate(r, kind, weights, registry=None):
    bot = kind(ARC, 35, 50, weights=weights)
    idx = 0 if r["left"] == "Agent" else 6
    frames = []

    def audit(t, d):
        if t * 60 >= len(frames) * 1000:
            frames.append(
                (
                    t,
                    d.qpos.copy(),
                    bool(abs(d.ctrl[idx + 1] - M.key_ctrl[0, idx + 1]) > 0.01),
                )
            )

    result = play(
        (int(r["seed"]), r["left"], r["right"]),
        registry=dict(
            PLAYERS if registry is None else registry, Agent=lambda *args: bot
        ),
        audit=audit,
    )
    if list(map(str, result)) != [
        r[k] for k in ("seed", "left", "right", "score", "ms", "punches", "invalid")
    ] or bot.pulses != int(r["agent_punches"]):
        raise RuntimeError(f"Could not reproduce rally {r['seed']}")
    return frames


def rink_point(x, y):
    # Pinhole projection for the fixed observer camera, from the same MJCF.
    cam = M.camera("match").id
    rot = np.empty(9)
    mj.mju_quat2Mat(rot, M.cam_quat[cam])
    v = (np.array([x, y, 0.914]) - M.cam_pos[cam]) @ rot.reshape(3, 3)
    pixels = H / (-2 * v[2] * np.tan(np.deg2rad(M.cam_fovy[cam] / 2)))
    return round(W / 2 + v[0] * pixels), round(H / 2 - v[1] * pixels)


def render(folder, font, out):
    settings = json.loads((folder / "settings.json").read_text())
    registry = PLAYERS.copy()
    agent_name = "Self-play RL"
    if settings.get("agent") == "Ricochet":
        from ricochet import Ricochet
        from ricochet_eval import RIVALS, player
        from ricochet_eval import weights as checkpoint

        agent_name = "Ricochet RL"
        cls = Ricochet
        weights = checkpoint("Attack")
        for name in RIVALS:
            registry[name] = lambda *args, n=name: player(n)
    else:
        cls = Attacker if settings.get("attack") else Rally
        weights = load(folder / "net-3.npz")
    with (folder / "test.csv").open() as f:
        rows = list(csv.DictReader(f))
    clips = choose(rows)
    if not clips:
        raise ValueError("No eligible rallies")
    examples = [(r, simulate(r, cls, weights, registry)) for r in clips]
    print(
        [(x["seed"], x["left"], x["right"], net(x), x["ms"]) for x in clips], flush=True
    )
    head, body, small = [ImageFont.truetype(font, n) for n in (40, 25, 19)]
    M.vis.global_.offwidth = W
    M.vis.global_.offheight = H
    M.vis.headlight.ambient[:] = 0.48
    M.vis.headlight.diffuse[:] = 0.57
    M.vis.headlight.specular[:] = 0.24
    d = mj.MjData(M)

    def label(a):
        return agent_name if a == "Agent" else a

    args = [
        "ffmpeg",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
        "-r",
        "30",
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out),
    ]
    with (
        mj.Renderer(M, H, W) as renderer,
        subprocess.Popen(args, stdin=subprocess.PIPE) as proc,
    ):
        for k, (r, frames) in enumerate(examples, 1):
            trail = deque(maxlen=10)
            last_pulse = -1000
            for t, q, pulse in frames:
                if pulse:
                    last_pulse = t
                d.qpos[:] = q
                mj.mj_forward(M, d)
                renderer.update_scene(d, camera="match")
                img = Image.fromarray(renderer.render())
                draw = ImageDraw.Draw(img, "RGBA")
                trail.append(rink_point(*q[12:14]))
                for i, (a, b) in enumerate(zip(trail, list(trail)[1:])):
                    draw.line((a, b), fill=(255, 153, 0, 16 + 14 * i), width=2 + i)
                draw.rectangle((0, 0, W, 94), fill=INK)
                draw.rectangle((0, H - 97, W, H), fill=INK)
                draw.rectangle((0, 0, 10, 94), fill=RED)
                draw.rectangle((W - 10, 0, W, 94), fill=BLUE)
                draw.text((40, 46), label(r["left"]), fill=RED, anchor="lm", font=head)
                draw.text(
                    (W - 40, 46), label(r["right"]), fill=BLUE, anchor="rm", font=head
                )
                draw.text(
                    (W // 2, 33),
                    "SO-101    /    AIR HOCKEY",
                    fill=WHITE,
                    anchor="mm",
                    font=body,
                )
                draw.text(
                    (W // 2, 68),
                    f"SELECTED RALLY    {k:02d} / {len(clips):02d}",
                    fill=MINT,
                    anchor="mm",
                    font=small,
                )
                draw.text(
                    (40, 657),
                    "LOCAL MUJOCO    /    CYBERWAVE SCENE",
                    fill=MINT,
                    anchor="lm",
                    font=small,
                )
                draw.text(
                    (40, 688),
                    f"START  {r['seed']}     /     0.5x REPLAY",
                    fill=WHITE,
                    anchor="lm",
                    font=small,
                )
                draw.text(
                    (W - 40, 673),
                    f"{t / 1000:.2f} s",
                    fill=WHITE,
                    anchor="rm",
                    font=head,
                )
                if t - last_pulse < 100:
                    draw.rounded_rectangle((524, 649, 756, 695), 10, fill=MINT)
                    draw.text(
                        (640, 673),
                        "RL   /   15 mm pulse",
                        fill=INK,
                        anchor="mm",
                        font=small,
                    )
                proc.stdin.write(img.tobytes())
            title = (
                label(r["left"] if int(r["score"]) > 0 else r["right"]) + " scores"
                if net(r)
                else "Time up   /   Draw"
            )
            draw.rounded_rectangle((395, 529, 885, 600), 14, fill=INK)
            draw.text((640, 564), title, anchor="mm", font=head, fill=WHITE)
            for _ in range(24):
                proc.stdin.write(img.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--font", default="DejaVuSans-Bold.ttf")
    parser.add_argument("--out", type=Path, default=Path("replay.mp4"))
    args = parser.parse_args()
    render(args.folder, args.font, args.out)
