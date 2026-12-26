#!/usr/bin/env python3
"""Optional talking-head eye check & subject cutout bridge reusing `reel-cover`.

Author: Amarshafan M (AmarFX) — https://github.com/amarshafan-m

When `analyze_video.py` detects a human presenter (`talking-head` or `hybrid`), run:
  python3 face_cut.py scan <video> --workdir ./yt_thumb [--t0 0] [--t1 30]
  python3 face_cut.py cut <frame.png> <name> --workdir ./yt_thumb [--margin 0.04]

Requires `reel-cover` dependencies (`dlib`, `rembg`, `~/cover/sp68.dat`). If missing,
prints the exact one-time `reel-cover/scripts/setup.sh` bootstrap command and exits non-zero.
"""
import argparse
import os
import shutil
import subprocess
import sys

REEL_SCRIPTS = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "reel-cover", "scripts")
)


def check_deps():
    missing = []
    for mod in ("dlib", "rembg", "onnxruntime"):
        try:
            __import__(mod)
        except ImportError:
            missing.append(mod)
    sp = os.path.expanduser("~/cover/sp68.dat")
    if not os.path.exists(sp):
        missing.append("~/cover/sp68.dat")
    if missing:
        setup_sh = os.path.join(REEL_SCRIPTS, "setup.sh")
        sys.stderr.write(
            f"Missing reel-cover cutout prerequisites: {', '.join(missing)}\n"
            f"Run: bash '{setup_sh}'\n"
        )
        sys.exit(2)


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    sc = sub.add_parser("scan")
    sc.add_argument("video")
    sc.add_argument("--workdir", default="./yt_thumb")
    sc.add_argument("--t0", type=float, default=0.0)
    sc.add_argument("--t1", type=float, default=30.0)
    sc.add_argument("--step", type=int, default=2)
    sc.add_argument("--candidates", type=int, default=12)
    sc.add_argument("--min-ear", type=float, default=0.22)

    cu = sub.add_parser("cut")
    cu.add_argument("frame")
    cu.add_argument("name")
    cu.add_argument("--workdir", default="./yt_thumb")
    cu.add_argument("--margin", type=float, default=0.04)

    args = p.parse_args()
    check_deps()

    wd = os.path.abspath(args.workdir)
    frames_dir = os.path.join(wd, "frames")
    os.makedirs(frames_dir, exist_ok=True)

    if args.cmd == "scan":
        subprocess.run(
            [
                sys.executable,
                os.path.join(REEL_SCRIPTS, "eyescan.py"),
                os.path.abspath(args.video),
                str(args.t0),
                str(args.t1),
                str(args.step),
            ],
            cwd=frames_dir,
            check=True,
        )
        subprocess.run(
            [
                sys.executable,
                os.path.join(REEL_SCRIPTS, "eyecheck.py"),
                os.path.abspath(args.video),
                str(args.candidates),
                str(args.min_ear),
            ],
            cwd=frames_dir,
            check=True,
        )
        print("Eye contact sheet:", os.path.join(frames_dir, "eyecheck.jpg"))
    elif args.cmd == "cut":
        subprocess.run(
            [
                sys.executable,
                os.path.join(REEL_SCRIPTS, "make_cut.py"),
                os.path.abspath(args.frame),
                args.name,
                str(args.margin),
            ],
            cwd=wd,
            check=True,
        )
        print("Cutout preview:", os.path.join(wd, f"{args.name}_prev.jpg"))


if __name__ == "__main__":
    main()
