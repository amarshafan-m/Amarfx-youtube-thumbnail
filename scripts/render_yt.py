#!/usr/bin/env python3
"""Render safe-margin-aware, CTR-optimized 16:9 YouTube thumbnails from variants.json.

Author: Amarshafan M (AmarFX) — https://github.com/amarshafan-m

Usage:
  python3 render_yt.py <variants.json> [--out ./yt_thumb]

Generates for each variant:
  - thumb_<name>.png           (1920x1080 full-res master)
  - thumb_<name>_1280x720.jpg  (1280x720 YouTube upload-ready <2MB JPEG)
And one verification proof sheet:
  - thumbs_check.jpg           (all variants with YouTube safe zone cyan guides,
                                red bottom-right '0:35' duration overlay,
                                top-right hover overlay, plus 320px mobile &
                                168px sidebar feed previews!)
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.abspath(os.path.join(HERE, ".."))
TEMPLATE_HTML = os.path.join(SKILL_ROOT, "templates", "thumbnail.html")
FONTS_ROOT = os.path.join(SKILL_ROOT, "resources", "fonts")


def find_chrome() -> str:
    candidates = [
        os.environ.get("YT_THUMB_CHROME", ""),
        os.path.expanduser(
            "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-*/chrome-headless-shell-mac-arm64/chrome-headless-shell"
        ),
        os.path.expanduser(
            "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_x64-*/chrome-headless-shell-mac-x64/chrome-headless-shell"
        ),
        os.path.expanduser(
            "~/.cache/hyperframes/chrome/chrome-headless-shell/linux64-*/chrome-headless-shell-linux64/chrome-headless-shell"
        ),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
    ]
    for pat in candidates:
        if not pat:
            continue
        for hit in sorted(glob.glob(pat)):
            if os.path.isfile(hit) and os.access(hit, os.X_OK):
                return hit
    sys.exit("No headless Chrome binary found. Install HyperFrames or set YT_THUMB_CHROME.")


def build_font_css() -> str:
    rules = []
    it_dir = os.path.join(FONTS_ROOT, "inter-tight", "files")
    for w in (500, 600, 700, 800, 900):
        f = os.path.join(it_dir, f"inter-tight-latin-{w}-normal.woff2")
        if os.path.exists(f):
            rules.append(
                f"@font-face {{ font-family: 'Inter Tight'; src: url('file://{f}') format('woff2'); font-weight: {w}; font-style: normal; }}"
            )
    jb_dir = os.path.join(FONTS_ROOT, "jetbrains-mono", "files")
    for w in (500, 600, 700, 800):
        f = os.path.join(jb_dir, f"jetbrains-mono-latin-{w}-normal.woff2")
        if os.path.exists(f):
            rules.append(
                f"@font-face {{ font-family: 'JetBrains Mono'; src: url('file://{f}') format('woff2'); font-weight: {w}; font-style: normal; }}"
            )
    return "\n".join(rules)


def make_bg(out_path: str, bg_hex: str, acc_hex: str, acc2_hex: str):
    H, W = 1080, 1920
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)

    def hex_bgr(h):
        h = h.lstrip("#")
        return np.array([int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)], np.float32)

    base = hex_bgr(bg_hex)
    acc1 = hex_bgr(acc_hex)
    acc2 = hex_bgr(acc2_hex)

    img = np.zeros((H, W, 3), np.float32)
    img[:] = base

    # Primary soft studio spotlight behind right hero + subtle ambient behind headline
    g1 = np.exp(-(((x - 1380) / 560) ** 2 + ((y - 520) / 440) ** 2))[:, :, None]
    g2 = np.exp(-(((x - 420) / 520) ** 2 + ((y - 460) / 420) ** 2))[:, :, None]
    img += g1 * acc1 * 0.28 + g2 * acc2 * 0.14

    # Crisp dark engineering micro-grid (reel-cover signature, restrained opacity)
    grid = ((x % 72) < 1.3) | ((y % 72) < 1.3)
    img[grid] += np.array([10, 8, 7], np.float32)

    # Radial edge vignette & 8-bit dither noise preventing banding
    r = np.sqrt(((x - 960) / 1160) ** 2 + ((y - 540) / 760) ** 2)
    img *= np.clip(1.08 - 0.36 * r, 0.52, 1.08)[:, :, None]
    img += np.random.default_rng(7).normal(0, 1.6, img.shape)
    cv2.imwrite(out_path, np.clip(img, 0, 255).astype(np.uint8))


def draw_safe_check_tile(png_path: str, title: str) -> np.ndarray:
    im = cv2.imread(png_path)
    vis = cv2.resize(im, (960, 540), interpolation=cv2.INTER_AREA)

    # Outer YouTube Safe Margin (5% H = 48px, 6.7% V = 36px at 960x540)
    cv2.rectangle(vis, (48, 36), (912, 504), (255, 220, 40), 2)

    # Top-right Watch Later / Queue hover danger box (x=840..960, y=0..105)
    overlay = vis.copy()
    cv2.rectangle(overlay, (840, 0), (960, 105), (0, 180, 255), -1)
    # Bottom-right YouTube Timestamp Duration Danger Zone (x=760..960, y=442..540)
    cv2.rectangle(overlay, (760, 442), (960, 540), (40, 40, 235), -1)
    vis = cv2.addWeighted(overlay, 0.34, vis, 0.66, 0)

    # Realistic YouTube duration badge ('0:35') inside danger corner
    cv2.rectangle(vis, (868, 488), (944, 524), (15, 15, 18), -1)
    cv2.putText(vis, "0:35", (880, 514), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (255, 255, 255), 2, cv2.LINE_AA)

    # Feed readability thumbnails embedded cleanly in upper strip bar below image
    strip = np.full((220, 960, 3), 18, dtype=np.uint8)
    mob = cv2.resize(im, (320, 180), interpolation=cv2.INTER_AREA)
    cv2.rectangle(mob, (268, 152), (312, 173), (12, 12, 14), -1)
    cv2.putText(mob, "0:35", (273, 167), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
    strip[20:200, 24:344] = mob
    cv2.putText(strip, "Mobile Feed 320x180", (24, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 190, 210), 1, cv2.LINE_AA)

    side = cv2.resize(im, (168, 94), interpolation=cv2.INTER_AREA)
    cv2.rectangle(side, (132, 74), (164, 90), (12, 12, 14), -1)
    cv2.putText(side, "0:35", (135, 86), cv2.FONT_HERSHEY_SIMPLEX, 0.30, (255, 255, 255), 1, cv2.LINE_AA)
    strip[60:154, 380:548] = side
    cv2.putText(strip, "Sidebar 168x94", (380, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 190, 210), 1, cv2.LINE_AA)

    cv2.putText(strip, f"Variant {title}", (585, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(strip, "Cyan = 5% Safe | Red = YT Timestamp", (585, 102), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (160, 180, 220), 1, cv2.LINE_AA)
    return np.vstack([vis, strip])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("variants", help="Path to variants.json")
    p.add_argument("--out", default="./yt_thumb", help="Output folder")
    args = p.parse_args()

    out_dir = os.path.abspath(args.out)
    os.makedirs(out_dir, exist_ok=True)
    with open(args.variants) as f:
        variants = json.load(f)

    chrome = find_chrome()
    font_css = build_font_css()
    with open(TEMPLATE_HTML) as f:
        base_html = f.read()

    check_tiles = []
    results = []

    for v in variants:
        name = v["name"]
        bg_path = os.path.join(out_dir, "bg_16x9.png")
        make_bg(bg_path, v.get("bg", "#12141a"), v.get("accent", "#2b66f6"), v.get("accent2", "#4381ff"))

        html_out = os.path.join(out_dir, f"render_{name}.html")
        payload = json.dumps(v)
        injected = base_html.replace(
            '<style id="font-css"></style>',
            f'<style id="font-css">{font_css}</style>',
        ).replace(
            "</body>",
            f"<script>document.addEventListener('DOMContentLoaded',()=>window.buildThumbnail({payload}));</script></body>",
        )
        with open(html_out, "w") as f:
            f.write(injected)

        png_1080 = os.path.join(out_dir, f"thumb_{name}.png")
        cmd = [
            chrome,
            "--headless",
            "--no-sandbox",
            "--disable-gpu",
            "--hide-scrollbars",
            "--window-size=1920,1080",
            "--virtual-time-budget=1500",
            f"--screenshot={png_1080}",
            "file://" + html_out,
        ]
        subprocess.run(cmd, capture_output=True, text=True, check=True)

        # Export YouTube official upload resolution 1280x720 (<2 MB)
        im = cv2.imread(png_1080)
        jpg_720 = os.path.join(out_dir, f"thumb_{name}_1280x720.jpg")
        im_720 = cv2.resize(im, (1280, 720), interpolation=cv2.INTER_AREA)
        cv2.imwrite(jpg_720, im_720, [cv2.IMWRITE_JPEG_QUALITY, 94])

        check_tiles.append(draw_safe_check_tile(png_1080, name))
        results.append(
            {
                "name": name,
                "png_1080": png_1080,
                "jpg_720": jpg_720,
                "jpg_720_bytes": os.path.getsize(jpg_720),
            }
        )

    sheet_path = os.path.join(out_dir, "thumbs_check.jpg")
    cv2.imwrite(sheet_path, np.vstack(check_tiles), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(json.dumps({"ok": True, "thumbs_check": sheet_path, "variants": results}, indent=2))


if __name__ == "__main__":
    main()
