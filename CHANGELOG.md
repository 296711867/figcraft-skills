# Changelog

## 2.1.0

### Scientific Visual Storytelling (Integrated into the Single `figcraft` Skill)
- **Pure-Vector Editorial Mechanism Explainer (`scripts/explainer_kit.py`)**: Added `encoder-decoder` (two-tower Transformer-style overview) and `mechanism-flow` (live-computed Scaled Dot-Product Self-Attention walkthrough) supporting `editorial` and warm `sketchnote` themes, with concrete running examples, verified attention/probability normalization, causal mask enforcement, typo guards, and `--strict-font-floor` (>= 6.0 pt for every visible character at 180 mm).
- **10 New Pure-Vector Mechanism Glyphs (`scripts/core/glyphs.py`, 26 → 36)**: Added `position_encoding`, `qkv_projection`, `causal_attention`, `cross_attention`, `mlp_network`, `embedding_memory`, `probability_bars`, `probability_table`, `recurrent_chain`, and `parallel_attention`; upgraded `attention_matrix` with optional explicit `weights`. Kept `EXPLAINER_COLORS` cleanly separate from the 5 architecture skins in `style_presets.py`.
- **Paper Storytelling & 16:9 Slide Deck Direction (`references/explainer.md`, `references/paper-storytelling.md`, `references/deck-direction.md`, `scripts/merge_deck.py`)**: Integrated 1–10 figure paper planning, 4 visual slide director styles (`journal-minimal`, `business-research`, `warm-notes`, `liquid-glass`), 6 `source-visuals` real-asset mounting patterns, `Keep / Change / Avoid` revision discipline, and a safe aspect-preserving, RGBA-white-composited, vector-PDF-preserving 16:9 deck merger (`merge_deck.py`).
- **Port-Aware RenderAudit v2 (`scripts/audit_figure.py`) & 8 Reproducible Showcase Suites (`showcase/`)**: Upgraded edge coverage validation to full 6-tuple port identity `(id, from, from_port, to, to_port, kind)` catching swapped K/V ports or dropped residual edges; expanded reproducible pure-vector showcases to cover Editorial Transformer & Sketchnote, FigCraft 2.1 Overview, 3DGS-SLAM RGB-D SCI Architecture, Ablation/Agreement Color + Grayscale Print Comparison, 4-Slide 16:9 Pure-Vector Academic Deck (`merge_deck.py`), and zero-install prompt `prompts/visual-explainer.md`.
- **Zero Regression on Single-Skill Invariant**: Repository still exposes strictly one `SKILL.md` (`skills/figcraft/SKILL.md`), lean footprint well under 1.5 MiB.

## 2.0.0

### Breaking Changes (Single-Skill Architecture)
- Consolidated the 9 fragmented v1 skills (`paper-figure`, `codex-figure-workflow`, `hand-svg-structure`, `parametric-diagram`, `data-figures-rerender`, `declarative-engine`, `game-arch-diagram`, `style-presets`, `visual-acceptance`) plus nested upstream `diagram-design/SKILL.md` into **one self-contained flagship skill**: `skills/figcraft/SKILL.md`.
- Removed pre-baked 5.1 MiB `gallery.html` and 100 generated demo renders from the skill install folder so `skills/figcraft/` installs cleanly at ~1.5 MiB with zero escaping links. See [docs/migration-v2.md](docs/migration-v2.md).

### Major Enhancements
- **SCI Architecture Engine (`scripts/sci_arch_kit.py`)**: Morandi white-interior flush-header standard, bookend-12 top/bottom header symmetry, 4 layouts (`bookend-12`, `columns`, `two-row`, `layered`), print-width-driven typography (`width_mm -> target pt`), CairoSVG-safe typographic `math_line()` sub/superscripts, 26 parameterized pure-vector scientific micro-visual glyphs, and built-in topology validation.
- **Publication Data Plots (`scripts/render.py`)**: Preserved all 20 chart templates and statistical checks; added 4 publication palettes (`morandi`, `nature`, `okabe-ito`, `grayscale`), `--title-mode auto` (no redundant top title on single paper figures), pure-vector `confusion` & `correlation` matrices, multi-model ROC/PR/Calibration series comparison, grayscale violin hatching, pre-write NaN guard, and `rc_context` isolation.
- **System Architecture & Skins (`scripts/system_arch.py`, `scripts/core/style_presets.py`)**: Synced `pastel` preset, added `morandi`, unified 5 skins with clean semantic keys (`accent_*` / `neutral_*` + legacy aliases), rider-chip bands, order badges, white-halo labels, and automated 6-defect collision checking.
- **Export, Static Linter & RenderAudit v2 (`scripts/export_and_lint.py`, `scripts/audit_figure.py`)**: Added 12 static SVG checks (`SVG001–SVG012`), one-command CairoSVG PDF/PNG export with browser fallback pages, and SHA-256-bound RenderAudit v2 ledgers.
- **Zero-Install Prompts & Hero Showcases**: Added copy-paste prompts under `prompts/` and 3 reproducible, visually audited Hero Showcases under `showcase/`.

## 1.0.0
- Initial multi-skill release covering probed-geometry SVG replication, parametric diagrams, frozen-table re-renders, style presets, Codex workflow, and 65-type paper-figure catalog.
