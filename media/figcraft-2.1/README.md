# FigCraft 2.1 Launch Film (`36.00s · 1920×1080 @ 30fps · D Major −14 LUFS`)

Deterministic, zero-dependency HTML/Canvas/SVG product launch film built directly from the real pure-vector showcase assets in `../../showcase/` (zero duplicated PNGs, zero added bytes to `skills/figcraft/`).

## Architecture

- **Single source of truth (`timeline.json` + `ledger.json`)**: 12 scenes (`0–1079` frames), 120 BPM, strict D Major harmonic progression, 10 leftward velocity-matched `Cut-the-Curve` seams (`±230 px`, mirrored quintic `power4.in` / `power4.out`), one 0.4 s (`12 frames / 19,200 stereo samples`) absolute visual + audio stillness pause (`F867–F878`), and one `Inverse Zoom` hero payoff (`F885`).
- **Real assets (`assets.json`)**: Directly mounts 13 verified pure-vector FigCraft renders (`transformer-explainer`, `attention_sketchnote`, `3dgs-slam-pipeline`, `sci-risk-pipeline`, `ablation-and-stats` color + hatched grayscale, `model-evaluation`, `slide-deck-preview`, `multi-agent-workspace` 3 skins, `legacy/before_after_ecg`, and `figcraft-overview`).
- **Deterministic clock (`js/engine.js`)**: Pure `window.__seekFrame(f)` / `window.__seekTo(t)` with zero `Date.now()`, zero `Math.random()`, and zero CSS transitions — bit-for-bit repeatable across parallel Headless Chrome CDP workers.

## Reproducing Locally

1. **Interactive browser preview** (serve from the repository root):

   ```bash
   python -m http.server 8000
   # Open http://127.0.0.1:8000/media/figcraft-2.1/index.html?preview=1
   # Space = play/pause, Left/Right Arrow = step frame
   ```

2. **Synthesize beat-locked D Major stereo soundtrack (`-14.0 LUFS`)**:

   ```bash
   # Point PYTHONPATH (or CLAUDE_MOTION_DIR) to a local checkout of the pure-Python sfx engine
   PYTHONPATH=/path/to/claude-motion python media/figcraft-2.1/cues/figcraft.py
   ```

3. **Capture verification stills or all 1,080 frames via parallel Chrome CDP**:

   ```bash
   python media/figcraft-2.1/render/capture.py --mode stills --workers 3
   python media/figcraft-2.1/render/capture.py --mode frames --workers 4 --clean
   ```

4. **Encode 1080p H.264/AAC MP4 + 9 s highlight GIF + EBUR128 verification**:

   ```bash
   python media/figcraft-2.1/render/encode.py
   ```

Outputs are written under `.artifacts/figcraft-2.1/` (git-ignored), while the Frame 0 poster and compact 9 s highlight GIF live under `media/preview/`.
