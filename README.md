<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-F2C200?style=flat-square&labelColor=16171B" alt="MIT license">
  <img src="https://img.shields.io/badge/works%20with-Antigravity-F4F4F2?style=flat-square&labelColor=16171B" alt="Antigravity">
  <img src="https://img.shields.io/badge/works%20with-Claude%20Code-F4F4F2?style=flat-square&labelColor=16171B" alt="Claude Code">
  <img src="https://img.shields.io/badge/output-1280x720%20%26%201920x1080-2B66F6?style=flat-square&labelColor=16171B" alt="1280x720 and 1920x1080">
</p>

<h1 align="center">YouTube Thumbnail Skill</h1>

<p align="center">
  <b>Generate safe-margin-aware, content-grounded 16:9 YouTube thumbnails directly from your video, project context, and brand assets.</b><br>
  Built by <b>Amarshafan M (AmarFX)</b> — <a href="https://fx.amarshafan.in">fx.amarshafan.in</a>
</p>

---

## Overview

Instead of generating garbled text or distorted UI with image diffusion models, this agent skill inspects your actual video and workspace context, extracts sharp keyframes (with optional eye-openness checks and subject cutouts via `reel-cover`), and renders 3 distinct HTML/CSS thumbnail variants through headless Chrome alongside a YouTube safe-zone and feed-scale proof sheet.

---

## What It Does

1. **Audits video & workspace context (`scripts/analyze_video.py`)**
   - Probes resolution and duration with `ffprobe`, extracts uniformly spaced frames via `ffmpeg`, scores sharpness/contrast/saturation/face presence with OpenCV, and builds `frames/hero_sheet.jpg` + `video_analysis.json` (`talking-head`, `hybrid`, or `software-ui` mode).
2. **Optional presenter eye-check & cutout (`scripts/face_cut.py`)**
   - When human presenters are detected, bridges into the companion `reel-cover` scripts (`eyescan.py`, `eyecheck.py`, `make_cut.py`) for open-eye frame selection and background removal.
3. **Renders 3 variants + safe-zone proof sheet (`scripts/render_yt.py`)**
   - Uses `templates/thumbnail.html` and bundled local `Inter Tight` and `JetBrains Mono` fonts to render:
     - `thumb_A.png`, `thumb_B.png`, `thumb_C.png` (`1920x1080` masters)
     - `thumb_A_1280x720.jpg`, `thumb_B_1280x720.jpg`, `thumb_C_1280x720.jpg` (`1280x720` YouTube upload-ready JPEGs)
     - `thumbs_check.jpg` showing outer `5%` H / `6.7%` V safe margins, top-right hover zone, bottom-right `0:35` duration badge exclusion zone, plus `320x180` Mobile Feed and `168x94` Sidebar previews.

---

## Structure

```text
youtube-thumbnail/
├── SKILL.md                  # Agent workflow and YouTube safe-zone rules
├── README.md
├── LICENSE
├── scripts/
│   ├── analyze_video.py      # Keyframe sampling, sharpness/face scoring & hero_sheet.jpg
│   ├── face_cut.py           # Optional reel-cover eye-scan & cutout bridge
│   └── render_yt.py          # Headless Chrome renderer + thumbs_check.jpg generator
├── templates/
│   └── thumbnail.html        # 1920x1080 HTML/CSS thumbnail template
└── resources/
    └── fonts/                # Bundled Inter Tight & JetBrains Mono webfonts (SIL OFL 1.1)
```

---

## Requirements

- **Python 3** with `opencv-python` (`cv2`) and `numpy`
- **`ffmpeg` & `ffprobe`** on `PATH`
- **Headless Chrome / Chromium** (auto-detects `YT_THUMB_CHROME`, HyperFrames `chrome-headless-shell`, Google Chrome on macOS, `google-chrome`, or `chromium`)
- **Optional (only for `talking-head` / `hybrid` face cutouts):** `reel-cover` skill dependencies (`dlib`, `rembg`, `onnxruntime`, and `~/cover/sp68.dat`)

---

## Quick Usage

```bash
# 1. Analyze your rendered video and generate frames/hero_sheet.jpg
python3 scripts/analyze_video.py path/to/video.mp4 --out ./yt_thumb

# 2. (Optional, talking-head/hybrid only) Scan eyes and cut out presenter
python3 scripts/face_cut.py scan path/to/video.mp4 --workdir ./yt_thumb --t0 0 --t1 30
python3 scripts/face_cut.py cut ./yt_thumb/frames/e_12.00.png c1 --workdir ./yt_thumb

# 3. Render 3 variants + thumbs_check.jpg from your variants.json
python3 scripts/render_yt.py ./yt_thumb/variants.json --out ./yt_thumb
```

> **Note:** If you install this skill outside `~/.gemini/config/skills/`, update the helper script paths in `SKILL.md` to match your local skills directory.

---

## Author

Created by **Amarshafan M (AmarFX)**
- GitHub: [https://github.com/amarshafan-m](https://github.com/amarshafan-m)
- Website: [https://fx.amarshafan.in](https://fx.amarshafan.in)

## License

- Skill scripts, templates, and documentation: MIT License — see [LICENSE](LICENSE).
- Bundled fonts in `resources/fonts/` (`Inter Tight` and `JetBrains Mono`) retain their respective SIL Open Font License 1.1 notices inside their subdirectories.
