"""Render a few scored rallies at 1x from the exact saved schedule."""

import argparse
import csv
import subprocess
from pathlib import Path
import mujoco as mj
from PIL import Image, ImageDraw, ImageFont
from league import play, M


def render(path, font, out):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    selected = []
    for seed, a, b in [
        (0, "Punch", "Follower"),
        (5, "Striker", "Punch"),
        (17, "Predictor", "Punch"),
    ]:
        pair = [
            r
            for r in rows
            if int(r["seed"]) == seed and {r["left"], r["right"]} == {a, b}
        ]
        assert len(pair) == 2 and not any(r["invalid"] for r in pair)
        selected.append(next(r for r in pair if r["left"] == a))
    large = ImageFont.truetype(font, 31)
    small = ImageFont.truetype(font, 20)
    M.vis.global_.offwidth = 1280
    M.vis.global_.offheight = 720
    proc = subprocess.Popen(
        [
            "ffmpeg",
            "-loglevel",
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
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            out,
        ],
        stdin=subprocess.PIPE,
    )
    try:
        with mj.Renderer(M, 720, 1280) as renderer:
            for r in selected:
                a, b = r["left"], r["right"]
                frames = []
                result = play((int(r["seed"]), a, b), frames)
                assert list(map(str, result)) == list(r.values())
                d = mj.MjData(M)
                for i, q in enumerate(frames):
                    d.qpos[:] = q
                    mj.mj_forward(M, d)
                    renderer.update_scene(d, camera="match")
                    img = Image.fromarray(renderer.render()).point(
                        lambda x: min(255, x * 1.42)
                    )
                    draw = ImageDraw.Draw(img)
                    draw.rectangle((0, 0, 1280, 78), fill="#0b1421")
                    draw.rectangle((0, 652, 1280, 720), fill="#0b1421")
                    draw.text((42, 38), a, font=large, anchor="lm", fill="#ff716f")
                    draw.text((1238, 38), b, font=large, anchor="rm", fill="#7eaaff")
                    draw.text(
                        (640, 38),
                        "SO-101   /   AIR HOCKEY",
                        font=small,
                        anchor="mm",
                        fill="white",
                    )
                    draw.text(
                        (42, 686),
                        "CYBERWAVE SCENE    /    MUJOCO SIMULATION",
                        font=small,
                        anchor="lm",
                        fill="#83e8d7",
                    )
                    draw.text(
                        (1238, 686),
                        f"START  {int(r['seed']):03}     /     {i / 30:.2f} s",
                        font=small,
                        anchor="rm",
                        fill="white",
                    )
                    proc.stdin.write(img.tobytes())
                winner = a if result[3] == 1 else b
                assert result[3]
                draw.rounded_rectangle((420, 553, 860, 623), 16, fill="#0b1421")
                draw.text(
                    (640, 588),
                    winner + "  scores",
                    font=large,
                    anchor="mm",
                    fill="white",
                )
                for _ in range(24):
                    proc.stdin.write(img.tobytes())
    finally:
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--font", default="DejaVuSans-Bold.ttf")
    parser.add_argument("--out", default="replay.mp4")
    args = parser.parse_args()
    render(Path("games.csv"), args.font, args.out)
