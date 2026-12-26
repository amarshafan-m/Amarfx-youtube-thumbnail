---
name: youtube-thumbnail
description: >-
  Generate safe-margin-aware, content-aware, high-CTR 16:9 YouTube thumbnails
  by analyzing the active conversation, project context, and created video.
  Reuses reel-cover eye-openness detection and cutout pipelines for talking-head
  footage, or frames crisp 3D UI hero compositions for software/plugin demos,
  rendering 3 distinct variants with safe-zone + feed-legibility verification.
---

# YouTube Thumbnail

Generate 3 click-rate-optimized `16:9` YouTube thumbnail variants (`1920×1080` master PNG + YouTube-compliant `1280×720` `< 2 MB` JPEG) plus a safe-margin & feed-scale proof sheet (`thumbs_check.jpg`).

Unlike raw AI-generated images that hallucinate misspelled text or distorted UI, this skill builds crisp vector/DOM typography directly from **real conversation & project facts** and **real video frames / app assets**, using `reel-cover` capabilities whenever a human speaker appears.

## 1. Context & Video Audit (Do First, No Guessing)

Gather the real story from the workspace and chat before writing a single word of copy:

1. **Read context files** if present: `brand/design.json`, `brand/design.md`, `SPEC.md`, `STORYLINES.md`, `README.md`, `audio_request.json`, `beats/vo_words.json`, and product logos/screenshots in `assets/`.
2. **Analyze the created video** via:
   ```bash
   S="$HOME/.gemini/config/skills/youtube-thumbnail/scripts"
   PATH="$HOME/.local/bin:$PATH" python3 "$S/analyze_video.py" <video.mp4> --out <workdir>
   ```
   Open `<workdir>/frames/hero_sheet.jpg` and read `<workdir>/video_analysis.json` to classify the visual mode:
   - **`talking-head` or `hybrid`** (faces detected): Run the `reel-cover` eye + cutout pipeline via `"$S/face_cut.py"`:
     ```bash
     python3 "$S/face_cut.py" scan <video.mp4> --workdir <workdir> --t0 0 --t1 <seconds>
     # Visually inspect <workdir>/frames/eyecheck.jpg: reject closed upper lids, down-gaze, blur, or mid-word mouth
     python3 "$S/face_cut.py" cut <workdir>/frames/e_<t>.png c1 --workdir <workdir>
     # Visually inspect <workdir>/c1_prev.jpg for clean hair edges and shoulder extension
     ```
     *(If `dlib`/`rembg` aren't installed yet, run `bash "$HOME/.gemini/config/skills/reel-cover/scripts/setup.sh"` once.)*
   - **`software-ui`** (product demo, plugin launch, code/workflow animation without presenter faces): Pick the clearest high-contrast UI frames from `<workdir>/frames/hero_sheet.jpg` alongside real app screenshots and the official transparent brand mark.

## 2. High-CTR Copy Strategy (Context-Driven, 2–5 Words)

YouTube thumbnails are scanned in `< 0.5s` at `320×180px` (mobile feed) and `168×94px` (suggested sidebar). Never copy a long video title verbatim — pair a curiosity/value hook with concrete truth from the chat:

- **Maximum `3–5` visible words** across headline + highlight box (plus 1 short mono badge like `FREE PLUGIN`).
- **Only verified truths:** Never invent fake metrics, savings percentages, or unverified claims. Use real verified facts (e.g., `FREE PLUGIN`, `1-CLICK TIMELINE`, `LOCAL-FIRST`, `Premiere Pro`).
- **Build 3 distinct CTR angles** in `<workdir>/variants.json`:
  - **Variant A — Core Value / Result Hook:** Names the concrete win + platform (`FREE PLUGIN` + `1-CLICK` / `[BRANDS]` / `IN PREMIERE`).
  - **Variant B — Pain / Workflow Shift Hook:** Triggers immediate editor curiosity without misleading clickbait (`NO MORE FOLDERS` / `EVERY` `[BRAND]` / `READY TO EDIT`).
  - **Variant C — Product Mark / Authority Hero:** Centers the glowing 3D brand logo + crisp workflow transformation (`BRAND BASE` / `100%` `[FREE]` / `LOCAL LIBRARY`).

## 3. Strict YouTube Safe Margins (`1920×1080` Canvas)

YouTube overlays UI badges over specific edges across Desktop, Mobile, and TV:

| Zone | `1920×1080` Bounds | Rule |
| :--- | :--- | :--- |
| **Outer Safe Frame** | `x: 96..1824`, `y: 72..1008` (`5%` H / `6.7%` V) | Keep ALL text, faces, eyes, pills, and key marks strictly inside. |
| **Bottom-Right Duration Pill** | `x: 1520..1920`, `y: 885..1080` (`0:35` overlay) | **HARD EXCLUSION** — zero essential copy, CTA badges, or eyes here. Ambient background/UI frame edge only. |
| **Top-Right Hover Corner** | `x: 1680..1920`, `y: 0..210` (Watch Later / Queue) | Keep headlines and key pills clear of the extreme top-right corner. |

## 4. Render & Verify Safe Zones + Feed Readability

Write `<workdir>/variants.json` (using absolute `file://` asset paths) and run:

```bash
PATH="$HOME/.local/bin:$PATH" python3 "$S/render_yt.py" <workdir>/variants.json --out <workdir>
```

Outputs generated:
- `thumb_A.png`, `thumb_B.png`, `thumb_C.png` (`1920×1080` masters)
- `thumb_A_1280x720.jpg`, `thumb_B_1280x720.jpg`, `thumb_C_1280x720.jpg` (`1280×720` `< 2 MB` YouTube upload-ready files)
- `thumbs_check.jpg` — Inspect this image directly! Verify:
  1. Every headline, highlight box, badge, and face stays completely inside the **cyan outer safe perimeter**.
  2. Nothing important enters the **red bottom-right `0:35` duration overlay** or **yellow top-right corner**.
  3. Every word remains crisp and readable inside the embedded **`320×180` Mobile Feed** and **`168×94` Sidebar** previews.
  4. If human eyes/hair cutouts were used (`Mode A/C`), check full-res hair edges and confirm eye openness up close.

## 5. Deliver

Present the 3 rendered PNG/JPG paths + safe-zone proof sheet, explain how the copy was grounded in the chat and video context, and recommend the highest-CTR variant in one clear sentence.

## Author

Created by **Amarshafan M (AmarFX)** — [GitHub](https://github.com/amarshafan-m) | [fx.amarshafan.in](https://fx.amarshafan.in) (MIT License; bundled fonts under SIL OFL 1.1).
