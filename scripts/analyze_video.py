#!/usr/bin/env python3
"""Content-aware video keyframe & face-presence analyzer for YouTube thumbnails.

Author: Amarshafan M (AmarFX) — https://github.com/amarshafan-m

Usage:
  python3 analyze_video.py <video> --out <workdir> [--samples 16]

Outputs:
  <workdir>/frames/f_<idx>_<time>s.png
  <workdir>/frames/hero_sheet.jpg        (sharpest, highest-contrast frames labeled)
  <workdir>/video_analysis.json          (duration, dimensions, face_detected, recommended mode, frame scores)
"""
import argparse
import json
import os
import subprocess
import sys

import cv2
import numpy as np


def probe_video(src: str):
    r = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height:format=duration",
            "-of",
            "json",
            src,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(r.stdout)
    stream = data["streams"][0]
    dur = float(data["format"]["duration"])
    return int(stream["width"]), int(stream["height"]), dur


def detect_faces(gray: np.ndarray) -> int:
    cascade_path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
    if not os.path.exists(cascade_path):
        return 0
    clf = cv2.CascadeClassifier(cascade_path)
    faces = clf.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=5, minSize=(48, 48))
    return int(len(faces)) if faces is not None else 0


def score_frame(bgr: np.ndarray):
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    sharp = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    luma = float(gray.mean())
    contrast = float(gray.std())
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    sat = float(hsv[:, :, 1].mean())
    faces = detect_faces(gray)
    # Penalize washed-out pure white/black transition flashes
    flash_penalty = 0.25 if (luma < 14 or luma > 225) else 1.0
    score = (np.log1p(sharp) * 18.0 + contrast * 0.9 + sat * 0.25) * flash_penalty
    return {
        "sharp": round(sharp, 1),
        "luma": round(luma, 1),
        "contrast": round(contrast, 1),
        "sat": round(sat, 1),
        "faces": faces,
        "score": round(float(score), 2),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video", help="Source video path")
    p.add_argument("--out", default="./yt_thumb", help="Output working directory")
    p.add_argument("--samples", type=int, default=16, help="Number of timestamps to sample")
    args = p.parse_args()

    src = os.path.abspath(args.video)
    out_dir = os.path.abspath(args.out)
    frames_dir = os.path.join(out_dir, "frames")
    os.makedirs(frames_dir, exist_ok=True)

    W, H, dur = probe_video(src)
    # Sample uniformly inside [0.25s .. dur - 0.5s] so fade-ins/tails don't dominate
    start = min(0.25, dur * 0.05)
    end = max(start + 0.5, dur - 0.4)
    times = np.linspace(start, end, max(4, args.samples))

    records = []
    sheet_tiles = []
    for idx, t in enumerate(times):
        t_val = round(float(t), 2)
        fpath = os.path.join(frames_dir, f"f_{idx:02d}_{t_val:.2f}s.png")
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t_val:.3f}", "-i", src, "-frames:v", "1", fpath],
            check=True,
        )
        bgr = cv2.imread(fpath)
        if bgr is None:
            continue
        metrics = score_frame(bgr)
        metrics["t"] = t_val
        metrics["path"] = fpath
        records.append(metrics)

        thumb = cv2.resize(bgr, (480, 270), interpolation=cv2.INTER_AREA)
        label = f"#{idx:02d} t={t_val:.2f}s  sc={metrics['score']:.0f}  face={metrics['faces']}"
        cv2.rectangle(thumb, (0, 0), (480, 32), (18, 20, 26), -1)
        cv2.putText(thumb, label, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
        sheet_tiles.append(thumb)

    while len(sheet_tiles) % 4 != 0:
        sheet_tiles.append(np.zeros((270, 480, 3), dtype=np.uint8))

    rows = [np.hstack(sheet_tiles[i : i + 4]) for i in range(0, len(sheet_tiles), 4)]
    sheet_path = os.path.join(frames_dir, "hero_sheet.jpg")
    cv2.imwrite(sheet_path, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])

    face_hits = sum(1 for r in records if r["faces"] > 0)
    mode = "talking-head" if face_hits >= max(2, len(records) // 4) else "software-ui"
    if face_hits > 0 and mode == "software-ui":
        mode = "hybrid"

    top_frames = sorted(records, key=lambda r: -r["score"])[:5]
    summary = {
        "video": src,
        "width": W,
        "height": H,
        "duration_s": round(dur, 3),
        "face_frames_detected": face_hits,
        "recommended_mode": mode,
        "hero_sheet": sheet_path,
        "top_candidates": top_frames,
        "all_frames": records,
    }
    meta_path = os.path.join(out_dir, "video_analysis.json")
    with open(meta_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps({"ok": True, "mode": mode, "duration_s": round(dur, 2), "hero_sheet": sheet_path, "meta": meta_path}))


if __name__ == "__main__":
    main()
