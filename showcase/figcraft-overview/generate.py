#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate Project Showcase: FigCraft 2.1 Unified Architecture & Workflow Overview (180 mm Pure-Vector PDF)."""
from __future__ import annotations

import json
from pathlib import Path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SCRIPTS = REPO / "skills" / "figcraft" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import audit_figure  # noqa: E402
from core.glyphs import glyph_bar_ablation, glyph_causal_attention, glyph_tcn_3d  # noqa: E402
from core.style_presets import get_explainer_palette  # noqa: E402
from core.svg_primitives import svg_open, txt, wire_line, wire_ortho  # noqa: E402
from core.typography import css_font_stack  # noqa: E402
import export_and_lint  # noqa: E402


def build_spec() -> dict:
    return {
        "type": "project-overview",
        "title": "FigCraft 2.1 · Unified Scientific & Technical Figure Engine",
        "width_mm": 180.0,
        "topology": {
            "components": [
                {"id": "in_paper", "label": "Paper / arXiv"},
                {"id": "in_data", "label": "Frozen CSV / JSON"},
                {"id": "in_code", "label": "Project Codebase"},
                {"id": "in_slides", "label": "Talk / Defense"},
                {"id": "in_import", "label": "Bitmap / Mermaid"},
                {"id": "router_skill", "label": "Single Entry SKILL.md"},
                {"id": "eng_explainer", "label": "Editorial Explainer & Sketchnote"},
                {"id": "eng_sci", "label": "SCI Morandi Architecture"},
                {"id": "eng_plots", "label": "20 Publication Data Plots"},
                {"id": "eng_sys_deck", "label": "5-Skin System Arch & 16:9 Deck"},
                {"id": "shared_core", "label": "Shared Vector Core"},
                {"id": "qa_gate", "label": "Linter + RenderAudit v2 + Visual QA"},
                {"id": "deliverables", "label": "Editable SVG / PDF / PNG / PPTX"},
            ],
            "connections": [
                {"id": "f01", "from": "in_paper", "to": "router_skill", "kind": "input"},
                {"id": "f02", "from": "in_data", "to": "router_skill", "kind": "input"},
                {"id": "f03", "from": "in_code", "to": "router_skill", "kind": "input"},
                {"id": "f04", "from": "in_slides", "to": "router_skill", "kind": "input"},
                {"id": "f05", "from": "in_import", "to": "router_skill", "kind": "input"},
                {"id": "f06", "from": "router_skill", "to": "eng_explainer", "kind": "route"},
                {"id": "f07", "from": "router_skill", "to": "eng_sci", "kind": "route"},
                {"id": "f08", "from": "router_skill", "to": "eng_plots", "kind": "route"},
                {"id": "f09", "from": "router_skill", "to": "eng_sys_deck", "kind": "route"},
                {"id": "f10", "from": "eng_explainer", "to": "qa_gate", "kind": "verify"},
                {"id": "f11", "from": "eng_sci", "to": "qa_gate", "kind": "verify"},
                {"id": "f12", "from": "eng_plots", "to": "qa_gate", "kind": "verify"},
                {"id": "f13", "from": "eng_sys_deck", "to": "qa_gate", "kind": "verify"},
                {"id": "f14", "from": "qa_gate", "to": "deliverables", "kind": "export"},
            ],
        },
    }


def _check_badge(x: float, y: float, size: float = 18.0, bg: str = "#467652") -> str:
    cx, cy = x + size / 2.0, y + size / 2.0
    return "\n".join(
        [
            f'  <rect x="{x:.1f}" y="{y:.1f}" width="{size:.1f}" height="{size:.1f}" rx="4.0" fill="{bg}"/>',
            f'  <path d="M {cx-4.6:.1f},{cy+0.2:.1f} L {cx-1.3:.1f},{cy+3.7:.1f} L {cx+4.8:.1f},{cy-3.7:.1f}" '
            f'fill="none" stroke="#FFFFFF" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>',
        ]
    )


def build_svg() -> str:
    p = get_explainer_palette("editorial")
    enc, dec, crs, io, nrm = p["encoder"], p["decoder"], p["cross"], p["io"], p["norm"]
    ink, muted = p["ink"], p["muted"]
    ff = css_font_stack("cjk-sans")
    W, H = 1440.0, 720.0

    extra_markers = {
        "arr-enc": enc["primary"],
        "arr-io": io["primary"],
        "arr-ink": ink,
        "arr-muted": muted,
    }
    lines = svg_open(
        W,
        H,
        bg="#FFFFFF",
        title="FigCraft 2.1 Unified Architecture & Workflow Overview",
        desc="Pure-vector project architecture overview of FigCraft 2.1 single-skill workflow",
        extra_markers=extra_markers,
        slug="figcraft-overview",
    )

    # Header
    lines.append('  <g id="header">')
    lines.append(txt(W / 2.0, 48.0, "FigCraft 2.1 · Unified Scientific & Technical Figure Engine", size=35.0, weight="700", fill=ink, anchor="middle", font=ff))
    lines.append(txt(W / 2.0, 80.0, "One self-contained skill (skills/figcraft/)  ·  Pure-vector SVG & 180 mm PDF  ·  Port-aware RenderAudit v2", size=18.2, weight="400", fill=muted, anchor="middle", font=ff))
    lines.append("  </g>")

    # Column headings (y = 114)
    lines.append(txt(162.0, 118.0, "1. Inputs (What You Bring)", size=19.0, weight="700", fill=ink, anchor="middle", font=ff))
    lines.append(txt(438.0, 118.0, "2. Single Skill", size=19.0, weight="700", fill=enc["deep"], anchor="middle", font=ff))
    lines.append(txt(798.0, 118.0, "3. Pure-Vector Engines", size=19.0, weight="700", fill=ink, anchor="middle", font=ff))
    lines.append(txt(1238.0, 118.0, "4. Verification & Deliverables", size=19.0, weight="700", fill=io["deep"], anchor="middle", font=ff))

    # ---- Column 1: 5 Inputs (x = 28..296, y = 132..638) ----
    inputs = [
        ("Paper / arXiv Draft", "Method & mechanism", enc["primary"], enc["soft"]),
        ("Frozen CSV / JSON", "Real experiment tables", io["primary"], io["soft"]),
        ("Project Codebase", "Modules & agents", dec["primary"], dec["soft"]),
        ("Talk / Defense Deck", "16:9 visual story", crs["primary"], crs["soft"]),
        ("Bitmap / Mermaid", "Probe & offline import", "#8A6A46", "#FBF6F0"),
    ]
    lines.append('  <g id="col-inputs">')
    lines.append(f'  <rect x="28.0" y="132.0" width="268.0" height="506.0" rx="12.0" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.35"/>')
    in_ys: list[float] = []
    for idx, (t1, t2, accent, tint) in enumerate(inputs):
        cy_top = 148.0 + idx * 96.0
        ch = 82.0
        in_ys.append(cy_top + ch / 2.0)
        lines.append(f'  <rect x="42.0" y="{cy_top:.1f}" width="240.0" height="{ch:.1f}" rx="8.0" fill="{tint}" stroke="{accent}" stroke-width="1.35"/>')
        lines.append(f'  <rect x="43.5" y="{cy_top+4.0:.1f}" width="5.0" height="{ch-8.0:.1f}" rx="2.5" fill="{accent}"/>')
        lines.append(txt(62.0, cy_top + 34.0, t1, size=18.2, weight="700", fill=ink, anchor="start", font=ff))
        lines.append(txt(62.0, cy_top + 61.0, t2, size=17.2, weight="400", fill=muted, anchor="start", font=ff))
    lines.append("  </g>")

    # ---- Column 2: Single Entry Skill Router (x = 344..532, y = 132..638) ----
    lines.append('  <g id="col-router">')
    lines.append(f'  <rect x="344.0" y="132.0" width="188.0" height="506.0" rx="14.0" fill="{enc["soft"]}" stroke="{enc["primary"]}" stroke-width="2.1"/>')
    # Top pill badge
    lines.append(f'  <rect x="364.0" y="150.0" width="148.0" height="34.0" rx="17.0" fill="{enc["primary"]}"/>')
    lines.append(txt(438.0, 173.0, "1 × SKILL.md", size=17.5, weight="700", fill="#FFFFFF", anchor="middle", font=ff))
    lines.append(txt(438.0, 210.0, "skills/figcraft/", size=17.2, weight="600", fill=enc["deep"], anchor="middle", font=ff))

    steps = [
        ("Freeze Facts", "Verified sources"),
        ("Auto-Route", "Fit 89 / 180 mm"),
        ("Story Plan", "1–10 figure brief"),
    ]
    for idx, (st1, st2) in enumerate(steps):
        sy = 232.0 + idx * 106.0
        lines.append(f'  <rect x="360.0" y="{sy:.1f}" width="156.0" height="76.0" rx="9.0" fill="#FFFFFF" stroke="{enc["border"]}" stroke-width="1.4"/>')
        lines.append(txt(438.0, sy + 32.0, st1, size=18.0, weight="700", fill=enc["deep"], anchor="middle", font=ff))
        lines.append(txt(438.0, sy + 57.0, st2, size=17.2, weight="400", fill=muted, anchor="middle", font=ff))
        if idx < len(steps) - 1:
            lines.append(wire_line(438.0, sy + 76.0, 438.0, sy + 102.0, color=enc["primary"], marker="arr-enc", width=1.8))

    # Bottom lean footprint badge
    lines.append(f'  <rect x="360.0" y="556.0" width="156.0" height="62.0" rx="8.0" fill="#FFFFFF" stroke="{enc["border"]}" stroke-width="1.2" stroke-dasharray="4,3"/>')
    lines.append(txt(438.0, 582.0, "1.21 MiB Pack", size=17.5, weight="700", fill=enc["deep"], anchor="middle", font=ff))
    lines.append(txt(438.0, 606.0, "Zero clutter", size=17.2, weight="400", fill=muted, anchor="middle", font=ff))
    lines.append("  </g>")

    # Wires Col 1 -> Col 2 via clean vertical collector bus at x = 318
    for iy in in_ys:
        lines.append(f'  <line x1="282.0" y1="{iy:.1f}" x2="318.0" y2="{iy:.1f}" stroke="{muted}" stroke-width="1.6"/>')
    lines.append(f'  <line x1="318.0" y1="{in_ys[0]:.1f}" x2="318.0" y2="{in_ys[-1]:.1f}" stroke="{muted}" stroke-width="1.6"/>')
    lines.append(wire_line(318.0, 385.0, 340.0, 385.0, color=enc["primary"], marker="arr-enc", width=2.2))

    # ---- Column 3: 4 Pure-Vector Engines + Shared Core (x = 580..1016, y = 132..638) ----
    lines.append('  <g id="col-engines">')
    lines.append(f'  <rect x="580.0" y="132.0" width="436.0" height="506.0" rx="12.0" fill="#FAFBFC" stroke="#CBD5E1" stroke-width="1.35"/>')

    eng_cfg = [
        ("Editorial Explainer & Sketchnote", "explainer_kit.py · 30s visual story", dec["primary"], dec["soft"], "causal"),
        ("SCI Morandi Method Figures", "sci_arch_kit.py · 4 Morandi layouts", enc["primary"], enc["soft"], "tcn"),
        ("20 Publication Data Plots", "render.py · 4 palettes & vector", io["primary"], io["soft"], "bars"),
        ("5-Skin System Arch & 16:9 Deck", "system_arch.py + merge_deck.py", crs["primary"], crs["soft"], "skins"),
    ]
    eng_ys: list[float] = []
    for idx, (e_title, e_sub, col, bg, icon_k) in enumerate(eng_cfg):
        ey = 148.0 + idx * 100.0
        eh = 86.0
        eng_ys.append(ey + eh / 2.0)
        lines.append(f'  <rect x="596.0" y="{ey:.1f}" width="404.0" height="{eh:.1f}" rx="9.0" fill="{bg}" stroke="{col}" stroke-width="1.5"/>')
        lines.append(txt(612.0, ey + 34.0, e_title, size=18.2, weight="700", fill=ink, anchor="start", font=ff))
        lines.append(txt(612.0, ey + 63.0, e_sub, size=17.2, weight="400", fill=muted, anchor="start", font=ff))
        # Crisp micro-visual on right side of each engine card
        ix, iy0, iw, ih = 918.0, ey + 11.0, 72.0, 64.0
        if icon_k == "causal":
            lines.append(glyph_causal_attention(ix, iy0, iw, ih, color=dec["primary"], n=4))
        elif icon_k == "tcn":
            lines.append(glyph_tcn_3d(ix - 2.0, iy0 + 3.0, iw + 2.0, ih - 6.0, color=enc["primary"]))
        elif icon_k == "bars":
            lines.append(glyph_bar_ablation(ix, iy0 + 2.0, iw, ih - 4.0, color=io["primary"], accent=crs["primary"]))
        else:
            # 5 skin swatches cleanly aligned
            sw_cols = ["#4B6F91", "#2A78D6", "#387BCD", "#0F172A", "#22D3EE"]
            for s_i, sc in enumerate(sw_cols):
                sx = ix + (s_i % 3) * 22.0 + 4.0
                sy = iy0 + 10.0 + (s_i // 3) * 24.0
                lines.append(f'  <rect x="{sx:.1f}" y="{sy:.1f}" width="17.0" height="17.0" rx="4.0" fill="{sc}" stroke="#FFFFFF" stroke-width="1.0"/>')

    # Shared Pure-Vector Core bar at bottom of Col 3
    lines.append(f'  <rect x="596.0" y="552.0" width="404.0" height="72.0" rx="9.0" fill="{nrm["soft"]}" stroke="{nrm["border"]}" stroke-width="1.5"/>')
    lines.append(txt(798.0, 581.0, "Shared Pure-Vector Foundation", size=18.0, weight="700", fill=nrm["deep"], anchor="middle", font=ff))
    lines.append(txt(798.0, 608.0, "36 Glyphs · Cambria Math · 65 Types · ≥ 6 pt", size=17.2, weight="400", fill=nrm["deep"], anchor="middle", font=ff))
    lines.append("  </g>")

    # Wires Col 2 -> Col 3 via distribution bus at x = 556
    lines.append(f'  <line x1="532.0" y1="341.0" x2="556.0" y2="341.0" stroke="{enc["primary"]}" stroke-width="2.0"/>')
    lines.append(f'  <line x1="556.0" y1="{eng_ys[0]:.1f}" x2="556.0" y2="{eng_ys[-1]:.1f}" stroke="{enc["primary"]}" stroke-width="2.0"/>')
    for ey_c in eng_ys:
        lines.append(wire_line(556.0, ey_c, 592.0, ey_c, color=enc["primary"], marker="arr-enc", width=1.8))

    # ---- Column 4: Quality Gate & Deliverables (x = 1064..1412, y = 132..638) ----
    lines.append('  <g id="col-deliver">')
    # Top: Quality Gate (y = 132..374, h = 242)
    lines.append(f'  <rect x="1064.0" y="132.0" width="348.0" height="242.0" rx="12.0" fill="{io["soft"]}" stroke="{io["primary"]}" stroke-width="1.8"/>')
    lines.append(txt(1238.0, 162.0, "Static & Visual Quality Gate", size=19.0, weight="700", fill=io["deep"], anchor="middle", font=ff))
    gates = [
        ("SVG001–SVG012 Linter", "Strict ≥ 6 pt floor & zero LaTeX"),
        ("Port-Aware RenderAudit", "Full-graph SHA-256 tamper lock"),
        ("Pixel Visual Sign-Off", "4-question topology inspection"),
    ]
    for idx, (g1, g2) in enumerate(gates):
        gy = 180.0 + idx * 62.0
        lines.append(f'  <rect x="1080.0" y="{gy:.1f}" width="316.0" height="52.0" rx="7.0" fill="#FFFFFF" stroke="{io["border"]}" stroke-width="1.2"/>')
        lines.append(_check_badge(1092.0, gy + 17.0, size=18.0, bg=io["primary"]))
        lines.append(txt(1120.0, gy + 23.0, g1, size=17.4, weight="700", fill=ink, anchor="start", font=ff))
        lines.append(txt(1120.0, gy + 44.0, g2, size=17.2, weight="400", fill=muted, anchor="start", font=ff))

    # Arrow Quality Gate -> Deliverables
    lines.append(wire_line(1238.0, 374.0, 1238.0, 404.0, color=io["primary"], marker="arr-io", width=2.2))

    # Bottom: Editable Deliverables (y = 408..638, h = 230)
    lines.append(f'  <rect x="1064.0" y="408.0" width="348.0" height="230.0" rx="12.0" fill="{enc["soft"]}" stroke="{enc["primary"]}" stroke-width="1.8"/>')
    lines.append(txt(1238.0, 438.0, "Publication Deliverables", size=19.0, weight="700", fill=enc["deep"], anchor="middle", font=ff))
    tiles = [
        ("Editable SVG", "Grouped layers", 1080.0, 456.0),
        ("180 mm PDF", "Pure vector", 1244.0, 456.0),
        ("600 dpi PNG", "Clean metadata", 1080.0, 544.0),
        ("16:9 Deck", "PPTX + PDF", 1244.0, 544.0),
    ]
    for t_main, t_sub, tx, ty in tiles:
        lines.append(f'  <rect x="{tx:.1f}" y="{ty:.1f}" width="152.0" height="74.0" rx="8.0" fill="#FFFFFF" stroke="{enc["border"]}" stroke-width="1.3"/>')
        lines.append(txt(tx + 76.0, ty + 32.0, t_main, size=17.8, weight="700", fill=enc["deep"], anchor="middle", font=ff))
        lines.append(txt(tx + 76.0, ty + 57.0, t_sub, size=17.2, weight="400", fill=muted, anchor="middle", font=ff))
    lines.append("  </g>")

    # Wires Col 3 -> Col 4 Quality Gate via collector bus at x = 1040
    for ey_c in eng_ys:
        lines.append(f'  <line x1="1000.0" y1="{ey_c:.1f}" x2="1040.0" y2="{ey_c:.1f}" stroke="{io["primary"]}" stroke-width="1.7"/>')
    lines.append(f'  <line x1="1040.0" y1="{eng_ys[0]:.1f}" x2="1040.0" y2="{eng_ys[-1]:.1f}" stroke="{io["primary"]}" stroke-width="1.7"/>')
    lines.append(wire_line(1040.0, 253.0, 1060.0, 253.0, color=io["primary"], marker="arr-io", width=2.2))

    # Footer install bar (y = 656..700)
    lines.append('  <g id="footer">')
    lines.append(f'  <rect x="28.0" y="656.0" width="1384.0" height="44.0" rx="8.0" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.2"/>')
    lines.append(
        txt(
            W / 2.0,
            684.0,
            "npx skills add 296711867/figcraft-skills   ·   Claude Code · Codex · Cursor · Antigravity · ZCode",
            size=17.8,
            weight="600",
            fill=enc["deep"],
            anchor="middle",
            font=ff,
        )
    )
    lines.append("  </g>")

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def main() -> int:
    spec = build_spec()
    spec_out = HERE / "spec.json"
    spec_out.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    svg_text = build_svg()
    svg_p = HERE / "figure.svg"
    pdf_p = HERE / "figure.pdf"
    preview = HERE / "preview.png"
    svg_p.write_text(svg_text, encoding="utf-8", newline="\n")

    lint = export_and_lint.lint_svg(svg_text, width_mm=180.0, strict_pure_vector=True, strict_font_floor=True)
    exp = export_and_lint.export_svg_files(svg_p, pdf_path=pdf_p, png_path=preview, scale=2.0, width_mm=180.0)
    audit_figure.strip_png_metadata(preview)
    with Image.open(preview) as im:
        pw, ph = im.size
    exp["png"] = {"file": "preview.png", "bytes": preview.stat().st_size, "width_px": pw, "height_px": ph, "scale": 2.0}

    manifest = {
        "engine": "FigCraft 2.1 Project Overview",
        "width_mm": 180.0,
        "files": ["figure.svg", "figure.pdf", "preview.png"],
        "lint": lint,
        "export": exp,
    }
    (HERE / "figure.manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    rec = audit_figure.init_audit(spec_out, preview, revision="r1", clean_metadata=False)
    (HERE / "audit.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    print(f"[FigCraft Overview] lint_ok={lint['ok']} pure_vector={lint['pure_vector']} min_pt={lint['min_print_font_pt']:.2f}")
    return 0 if lint["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
