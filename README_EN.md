<div align="center">

# FigCraft

**Turn papers, frozen experiment tables, and codebases into editable, publication-ready figures.**

[简体中文](README.md) · English · [Zero-Install Prompts](prompts/quick-start-en.md) · [Installation](docs/installation.md) · [v1 → v2 Migration](docs/migration-v2.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Skill](https://img.shields.io/badge/skill-1%20unified%20entry-2B4C6F)](skills/figcraft/SKILL.md)
[![Chart Types](https://img.shields.io/badge/chart%20types-65-4D7C64)](skills/figcraft/references/chart-catalog.md)
[![Showcases](https://img.shields.io/badge/showcases-8%20reproducible-8B5E3C)](#reproducible-showcases)
[![LINUX DO](https://img.shields.io/badge/Community-LINUX%20DO-387BCD)](https://linux.do/)

</div>

AI-generated paper figures usually fail in predictable ways: web-card styling that looks out of place in journals, misaligned math glyphs, crossed arrows, or silently altered data points.

FigCraft packages the full scientific figure workflow into **one self-contained agent skill (`figcraft`)**. Share your paper draft, CSV table, codebase, or reference screenshot in plain language; FigCraft selects the right pipeline, writes editable vector source, exports print-ready PDF/PNG, and gates delivery with static linting and visual verification.

<p align="center">
  <img src="media/preview/figcraft-2.1.gif" alt="FigCraft 2.1 Launch Film 9-second highlight preview" width="100%">
</p>

<p align="center">
  <sub><b>FigCraft 2.1 Launch Film Highlight (9 s preview of the 36 s 1080p film built directly from real showcase figures)</b> · <a href="media/figcraft-2.1/README.md">Deterministic Film Source & Reproduction</a> · <a href="media/preview/figcraft-2.1-poster.png">1080p Poster</a></sub>
</p>

<p align="center">
  <img src="showcase/transformer-explainer/preview.png" alt="FigCraft 2.1 Pure-Vector Transformer Editorial Mechanism Explainer" width="100%">
</p>

<p align="center">
  <sub><b>Hero 01: Editorial Mechanism Explainer (Pure Vector · 180 mm PDF · >= 6.0 pt Font Floor)</b> · <a href="showcase/transformer-explainer/figure.svg">Editable SVG</a> · <a href="showcase/transformer-explainer/figure.pdf">Vector PDF</a> · <a href="showcase/transformer-explainer/generate.py">Source</a> · <a href="showcase/transformer-explainer/audit.json">Port-Aware Audit</a></sub>
</p>

<p align="center">
  <img src="showcase/3dgs-slam-pipeline/preview.png" alt="FigCraft 2.1 SCI 3DGS-SLAM RGB-D Method Architecture Showcase" width="100%">
</p>

<p align="center">
  <sub><b>Hero 02: SCI CV & 3D Robotics Method Architecture (3DGS-SLAM RGB-D Morandi Pure Vector · 180 mm PDF)</b> · <a href="showcase/3dgs-slam-pipeline/figure.svg">Editable SVG</a> · <a href="showcase/3dgs-slam-pipeline/figure.pdf">Vector PDF</a> · <a href="showcase/3dgs-slam-pipeline/generate.py">Source</a> · <a href="showcase/3dgs-slam-pipeline/audit.json">Audit Ledger</a></sub>
</p>

---

## 30-Second Quick Start

### Install the Single Skill

```bash
npx skills add 296711867/figcraft-skills
```

The repository exposes **exactly one skill (`skills/figcraft/`)** across Claude Code, Codex, Cursor, Antigravity, and ZCode. No cluttered multi-skill menus and no broken cross-folder links. See [docs/installation.md](docs/installation.md) for manual installation.

Then describe what you need:

```text
Read the Method section of this paper and draw a 180 mm double-column Figure 1
in Morandi white-interior vector style with real scientific micro-visuals.
Keep editable SVG and verify every arrow and math symbol.
```

```text
Plot a 4-panel Ablation Violin, Forest 95% CI, Bland-Altman, and OLS Regression figure
from this frozen CSV, exporting both color and print-safe grayscale versions at 180 mm / 600 dpi.
```

Prefer zero setup? Copy [prompts/quick-start-en.md](prompts/quick-start-en.md) or [prompts/visual-explainer.md](prompts/visual-explainer.md) straight into any chat.

---

## Architecture Overview & Capabilities by Input

<p align="center">
  <img src="showcase/figcraft-overview/preview.png" alt="FigCraft 2.1 Unified Architecture and Verification Workflow" width="100%">
</p>

<p align="center">
  <sub><b>FigCraft 2.1 End-to-End Architecture (drawn natively by FigCraft's pure-vector engine)</b> · <a href="showcase/figcraft-overview/figure.svg">Editable SVG</a> · <a href="showcase/figcraft-overview/figure.pdf">Vector PDF</a> · <a href="showcase/figcraft-overview/generate.py">Source</a> · <a href="showcase/figcraft-overview/audit.json">Audit Ledger</a></sub>
</p>

| Input | Automatic Route | Deliverables |
|---|---|---|
| Paper / arXiv link for README or talks | **Editorial Mechanism Explainer & Planning** | Pure-vector 30-second mechanism explainers (`editorial` / `sketchnote`), 1–10 figure story planning, verified attention/probability math |
| Paper methods for journal submission | **SCI Method Architecture** | Pure-vector SVG, PDF, 2.5× PNG with Morandi flush headers, 36 scientific micro-visuals, and print-width font scaling |
| Frozen CSV / JSON results | **Publication Data Plots** | 20 runnable scientific templates, 4 palettes (`morandi`, `nature`, `okabe-ito`, `grayscale`), SHA-256 provenance, zero redundant top title |
| Talk / defense slides | **16:9 Visual Slide Deck Director** | 4 visual styles, real source-visual mounting, safe aspect-preserving PPTX & vector-preserving PDF merger (`merge_deck.py`) |
| Codebase or system design | **System & Multi-Agent Architecture** | Source-verified modules, 5 swappable style skins (`morandi`, `academic`, `pastel`, `web`, `tech`), 6-defect collision check |
| Reference screenshot, Mermaid, draw.io | **Probed-Geometry Replication & Import** | Box/palette extraction (`probe_geometry.py`) or structured offline extraction (`scripts/importers/`) → clean editable vector |

FigCraft also bundles **45 general layout type guides** plus **20 runnable Python scientific templates** — 65 chart types indexed in [chart-catalog.md](skills/figcraft/references/chart-catalog.md).

---

## Reproducible Showcases

All 8 showcase suites below are rendered directly from scripts inside this repository, each paired with source code, editable vectors, and a SHA-256-verified `audit.json` ledger.

### Showcase 03: SCI Biomedical Time-Series Pipeline (`bookend-12` Morandi Pure Vector)

<p align="center">
  <img src="showcase/sci-risk-pipeline/preview.png" alt="FigCraft 2.1 SCI Biomedical Risk Pipeline Showcase" width="100%">
</p>

<p align="center">
  <sub><a href="showcase/sci-risk-pipeline/figure.svg">Editable SVG</a> · <a href="showcase/sci-risk-pipeline/figure.pdf">Vector PDF</a> · <a href="showcase/sci-risk-pipeline/generate.py">Source</a> · <a href="showcase/sci-risk-pipeline/audit.json">Audit Ledger</a></sub>
</p>

### Showcase 04: Live-Computed Sketchnote Attention Walkthrough (Pure Vector)

<p align="center">
  <img src="showcase/transformer-explainer/attention_sketchnote.png" alt="Live-computed pure-vector Sketchnote attention diagram" width="96%">
</p>

### Showcase 05: 4-Panel Ablation & Agreement Suite (Color + Print-Safe Grayscale)

One deterministic synthetic benchmark spec rendered with `render.py` across both `nature` color and hatched `grayscale` palettes so distributions remain distinguishable in black-and-white print.

<p align="center">
  <img src="showcase/ablation-and-stats/preview.png" width="49%" alt="4-panel ablation and agreement suite in nature color palette">
  <img src="showcase/ablation-and-stats/variant_grayscale.png" width="49%" alt="4-panel ablation and agreement suite in print-safe hatched grayscale">
</p>

<p align="center">
  <sub><b>Left: nature color · Right: print-safe hatched grayscale</b> · <a href="showcase/ablation-and-stats/figure.svg">Editable SVG</a> · <a href="showcase/ablation-and-stats/figure.pdf">Vector PDF</a> · <a href="showcase/ablation-and-stats/generate.py">Source</a> · <a href="showcase/ablation-and-stats/audit.json">Audit Ledger</a></sub>
</p>

### Showcase 06: 4-Panel Model Evaluation (180 mm · 600 dpi · Pure Vector)

All four panels compute directly from the same frozen benchmark predictions (`showcase/model-evaluation/data/predictions.json`), with pure-vector confusion matrix cells and colorbar (zero embedded raster `<image>` tags).

<p align="center">
  <img src="showcase/model-evaluation/preview.png" alt="4-panel pure-vector model evaluation" width="94%">
</p>

### Showcase 07: 16:9 Academic Research Slide Deck (`merge_deck.py`, 4/4 Pure-Vector PDF Pages)

Demonstrates uniform `960 × 540 pt` aspect-preserving `contain` mounting of a journal-minimal cover slide alongside three real pure-vector FigCraft PDFs — zero stretching and zero raster blur.

<p align="center">
  <img src="showcase/slide-deck-preview/preview.png" alt="16:9 4-slide pure-vector academic research deck contact sheet" width="96%">
</p>

<p align="center">
  <sub><a href="showcase/slide-deck-preview/demo-deck.pdf">Download 4-Page Pure-Vector PDF Deck</a> · <a href="showcase/slide-deck-preview/generate.py">Source</a> · <a href="showcase/slide-deck-preview/audit.json">Audit Ledger</a></sub>
</p>

### Showcase 08: Multi-Agent Research Workspace (One Source, Five Skins)

Change `--style` without touching a single coordinate: `pastel` (default card style), `academic`, `morandi`, `web`, or verified high-contrast `tech`.

<p align="center">
  <img src="showcase/multi-agent-workspace/preview.png" alt="Multi-agent architecture in pastel skin" width="96%">
</p>

<p align="center">
  <img src="showcase/multi-agent-workspace/variant_academic.png" width="48%" alt="Same source in academic skin">
  <img src="showcase/multi-agent-workspace/variant_tech.png" width="48%" alt="Same source in tech skin">
</p>

### Reference Bitmap Replication

<p align="center">
  <img src="showcase/legacy/before_after_ecg.png" width="100%" alt="ECG pipeline before and after">
</p>

---

## Quality Engineering

- **Print-driven typography**: SVG font sizes derive from target print width (`width_mm`) so text stays legible once placed in two-column LaTeX layouts.
- **CairoSVG-safe math & static linter (`SVG001–SVG012`)**: Explicit positioned sub/superscripts avoid CairoSVG centered `<tspan>` bugs, catch raw LaTeX leaks, verify fonts, and flag embedded rasters honestly.
- **RenderAudit v2**: SHA-256-bound verification ledgers (`audit_figure.py`) automatically invalidate stale PASS verdicts whenever a figure or spec changes.

## CLI Quick Reference

```bash
python skills/figcraft/scripts/doctor.py
python skills/figcraft/scripts/explainer_kit.py --self-test --layout encoder-decoder --out figure-output/transformer
python skills/figcraft/scripts/sci_arch_kit.py --self-test --out figure-output/sci-demo
python skills/figcraft/scripts/render.py --spec skills/figcraft/examples/specs/roc.json --palette morandi --out figure-output
python skills/figcraft/scripts/system_arch.py --self-test --style all --out figure-output/sys-demo
python skills/figcraft/scripts/merge_deck.py figure-output/deck --fit contain --format pptx,pdf
python skills/figcraft/scripts/gallery.py --render-demos --out figure-output/gallery.html
python skills/figcraft/scripts/check.py --full
python tools/check_distribution.py
```

## Community & License

- Linked with and grateful to the [LINUX DO](https://linux.do/) community.
- Released under the [MIT License](LICENSE). Third-party MIT notices are listed in [NOTICE.md](NOTICE.md).
- Showcase figures use public textbook formulations or clearly labeled synthetic demo fixtures for reproducibility; do not copy showcase data directly into personal submissions.
