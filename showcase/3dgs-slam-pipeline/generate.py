#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate SCI CV/Robotics Showcase: Pure-Vector 3DGS-SLAM Morandi Architecture (180 mm PDF).

Illustrates the standard textbook 3D Gaussian Splatting RGB-D SLAM framework
(Kerbl et al. 2023; Matsuki et al. / Keetha et al. 2024) in FigCraft's strict
SCI Morandi white-interior publication style (zero top banner, zero bottom summary bar).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SCRIPTS = REPO / "skills" / "figcraft" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import audit_figure  # noqa: E402
from core.style_presets import MORANDI_STAGES  # noqa: E402
from core.svg_primitives import badge_label, math_line, stage_box, sub_box, svg_open, txt, wire_line, wire_ortho  # noqa: E402
from core.typography import css_font_stack  # noqa: E402
import export_and_lint  # noqa: E402


def build_spec() -> dict:
    return {
        "type": "sci-architecture",
        "layout": "columns-3dgs",
        "width_mm": 180.0,
        "source": "Textbook 3D Gaussian Splatting RGB-D SLAM formulation (Kerbl et al. 2023; public SLAM paradigm)",
        "topology": {
            "components": [
                {"id": "A1", "label": "RGB-D Keyframe Stream"},
                {"id": "A2", "label": "SE(3) Camera Tracking"},
                {"id": "B1", "label": "3D Gaussian Map Primitives"},
                {"id": "B2", "label": "Jacobian 2D Splat Projection"},
                {"id": "C1", "label": "16x16 Tile Depth Sorting"},
                {"id": "C2", "label": "Front-to-Back Alpha Blending"},
                {"id": "D1", "label": "Photometric & Depth Loss"},
                {"id": "D2", "label": "Adaptive Density Control"},
            ],
            "connections": [
                {"id": "g01", "from": "A1", "to": "A2", "kind": "intra"},
                {"id": "g02", "from": "A2", "to": "B1", "kind": "bridge"},
                {"id": "g03", "from": "B1", "to": "B2", "kind": "intra"},
                {"id": "g04", "from": "B2", "to": "C1", "kind": "bridge"},
                {"id": "g05", "from": "C1", "to": "C2", "kind": "intra"},
                {"id": "g06", "from": "C2", "to": "D1", "kind": "bridge"},
                {"id": "g07", "from": "D1", "to": "D2", "kind": "intra"},
                {"id": "g08", "from": "D2", "to": "B1", "kind": "feedback"},
            ],
        },
    }


# ---------------------------------------------------------------------------
# Domain-Specific Pure-Vector 3D Vision / SLAM Micro-Visuals
# ---------------------------------------------------------------------------
def _glyph_rgbd_frustum(x: float, y: float, w: float, h: float, col: str) -> str:
    """Camera frustum rays + stacked RGB & Depth keyframe sheets."""
    cx, cy = x + 28.0, y + h / 2.0
    rx1, rx2 = x + 82.0, x + w - 22.0
    elems = [
        # Frustum cone
        f'  <polygon points="{cx:.1f},{cy:.1f} {rx1:.1f},{y+14:.1f} {rx1:.1f},{y+h-14:.1f}" fill="{col}" fill-opacity="0.12" stroke="{col}" stroke-width="1.2"/>',
        f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.0" fill="{col}"/>',
        # RGB sheet
        f'  <rect x="{rx1:.1f}" y="{y+12:.1f}" width="{rx2-rx1:.1f}" height="{h-34:.1f}" rx="3.0" fill="#EEF4FA" stroke="#4B6F91" stroke-width="1.3"/>',
        # Depth sheet offset
        f'  <rect x="{rx1+14:.1f}" y="{y+22:.1f}" width="{rx2-rx1:.1f}" height="{h-34:.1f}" rx="3.0" fill="#FBF6F0" stroke="{col}" stroke-width="1.3"/>',
        # Depth contour lines inside depth sheet
        f'  <ellipse cx="{rx1+14+(rx2-rx1)*0.48:.1f}" cy="{y+22+(h-34)*0.52:.1f}" rx="28.0" ry="15.0" fill="{col}" fill-opacity="0.22" stroke="{col}" stroke-width="1.0"/>',
        f'  <ellipse cx="{rx1+14+(rx2-rx1)*0.48:.1f}" cy="{y+22+(h-34)*0.52:.1f}" rx="15.0" ry="8.0" fill="{col}" fill-opacity="0.34" stroke="none"/>',
    ]
    return "\n".join(elems)


def _glyph_se3_trajectory(x: float, y: float, w: float, h: float, col: str) -> str:
    """Smooth 3D SE(3) camera trajectory with frustum pose keyframes."""
    pts = [
        (x + 20, y + h - 18),
        (x + w * 0.34, y + h * 0.42),
        (x + w * 0.64, y + h * 0.68),
        (x + w - 24, y + 20),
    ]
    d = f"M {pts[0][0]:.1f},{pts[0][1]:.1f} C {x+w*0.24:.1f},{y+10:.1f} {x+w*0.58:.1f},{y+h-6:.1f} {pts[-1][0]:.1f},{pts[-1][1]:.1f}"
    elems = [f'  <path d="{d}" fill="none" stroke="{col}" stroke-width="2.0"/>']
    for idx, (px, py) in enumerate(pts):
        # Tiny camera frustum triangle at each keyframe
        elems.append(f'  <polygon points="{px:.1f},{py:.1f} {px+12:.1f},{py-7:.1f} {px+12:.1f},{py+7:.1f}" fill="#FFFFFF" stroke="{col}" stroke-width="1.3"/>')
        elems.append(f'  <circle cx="{px:.1f}" cy="{py:.1f}" r="3.0" fill="{col if idx == len(pts)-1 else "#FFFFFF"}" stroke="{col}" stroke-width="1.3"/>')
    return "\n".join(elems)


def _glyph_3d_gaussians(x: float, y: float, w: float, h: float, col: str) -> str:
    """Translucent anisotropic 3D Gaussian ellipsoids with covariance principal axes."""
    ellipses = [
        (x + w * 0.28, y + h * 0.54, 38.0, 18.0, -24.0, "#4B6F91", 0.28),
        (x + w * 0.56, y + h * 0.42, 44.0, 21.0, 18.0, "#4D7C64", 0.26),
        (x + w * 0.72, y + h * 0.66, 32.0, 14.0, -12.0, "#B57B45", 0.28),
        (x + w * 0.46, y + h * 0.64, 24.0, 12.0, 32.0, "#7D6B99", 0.30),
    ]
    elems = []
    for cx, cy, rx, ry, ang, c, op in ellipses:
        rad = math.radians(ang)
        cos_a, sin_a = math.cos(rad), math.sin(rad)
        # Outer & inner concentric iso-density contours (pure explicit SVG rotate on geometry only — no text!)
        elems.append(f'  <ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" transform="rotate({ang:.0f} {cx:.1f} {cy:.1f})" fill="{c}" fill-opacity="{op}" stroke="{c}" stroke-width="1.25"/>')
        elems.append(f'  <ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx*0.52:.1f}" ry="{ry*0.52:.1f}" transform="rotate({ang:.0f} {cx:.1f} {cy:.1f})" fill="{c}" fill-opacity="{op+0.18:.2f}" stroke="none"/>')
        # Principal major axis tick
        elems.append(f'  <line x1="{cx-rx*0.85*cos_a:.1f}" y1="{cy-rx*0.85*sin_a:.1f}" x2="{cx+rx*0.85*cos_a:.1f}" y2="{cy+rx*0.85*sin_a:.1f}" stroke="{c}" stroke-width="0.9" stroke-dasharray="2.5,2"/>')
        elems.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.2" fill="{c}"/>')
    return "\n".join(elems)


def _glyph_splat_projection(x: float, y: float, w: float, h: float, col: str) -> str:
    """3D ellipsoid projecting via Jacobian onto 2D image-plane splat."""
    # Left 3D ellipsoid
    lx, ly = x + 48.0, y + h * 0.52
    rx, ry = x + w - 58.0, y + h * 0.52
    elems = [
        f'  <ellipse cx="{lx:.1f}" cy="{ly:.1f}" rx="28.0" ry="16.0" transform="rotate(-22 {lx:.1f} {ly:.1f})" fill="{col}" fill-opacity="0.22" stroke="{col}" stroke-width="1.3"/>',
        f'  <line x1="{lx+22:.1f}" y1="{ly-14:.1f}" x2="{rx-22:.1f}" y2="{ry-18:.1f}" stroke="#94A3B8" stroke-width="1.0" stroke-dasharray="3,2"/>',
        f'  <line x1="{lx+22:.1f}" y1="{ly+14:.1f}" x2="{rx-22:.1f}" y2="{ry+18:.1f}" stroke="#94A3B8" stroke-width="1.0" stroke-dasharray="3,2"/>',
        # Right 2D image plane frame + projected splat
        f'  <rect x="{rx-28:.1f}" y="{y+12:.1f}" width="64.0" height="{h-24:.1f}" rx="3.0" fill="#F8FAFC" stroke="{col}" stroke-width="1.3"/>',
        f'  <ellipse cx="{rx+4:.1f}" cy="{ry:.1f}" rx="20.0" ry="12.0" transform="rotate(14 {rx+4:.1f} {ry:.1f})" fill="{col}" fill-opacity="0.35" stroke="{col}" stroke-width="1.2"/>',
        f'  <circle cx="{rx+4:.1f}" cy="{ry:.1f}" r="2.3" fill="{col}"/>',
    ]
    return "\n".join(elems)


def _glyph_tile_grid(x: float, y: float, w: float, h: float, col: str) -> str:
    """16x16 screen tile grid with active highlighted tile & depth-sorted chips."""
    gw, gh = 112.0, h - 18.0
    gx, gy = x + 16.0, y + 9.0
    cols, rows = 4, 3
    cw, ch = gw / cols, gh / rows
    elems = []
    for r in range(rows):
        for c in range(cols):
            hi = (r, c) in ((0, 2), (1, 1), (1, 2))
            fill = "#C2D8CA" if hi else "#FFFFFF"
            elems.append(f'  <rect x="{gx+c*cw:.1f}" y="{gy+r*ch:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="{fill}" stroke="#94A3B8" stroke-width="0.9"/>')
    elems.append(f'  <rect x="{gx:.1f}" y="{gy:.1f}" width="{gw:.1f}" height="{gh:.1f}" fill="none" stroke="{col}" stroke-width="1.35"/>')
    # Right side: depth-sorted stack z_1 < z_2 < z_3
    sx = gx + gw + 22.0
    sw = w - (sx - x) - 16.0
    shades = ["#2F5B46", "#4D7C64", "#86B099", "#C2D8CA"]
    for i, sc in enumerate(shades):
        sy = gy + 4.0 + i * ((gh - 8.0) / 4.0)
        elems.append(f'  <rect x="{sx:.1f}" y="{sy:.1f}" width="{sw:.1f}" height="12.0" rx="2.5" fill="{sc}" stroke="#FFFFFF" stroke-width="0.8"/>')
    return "\n".join(elems)


def _glyph_alpha_blending(x: float, y: float, w: float, h: float, col: str) -> str:
    """Front-to-back ray passing through translucent Gaussian layers into final pixel."""
    cy = y + h * 0.50
    elems = [f'  <line x1="{x+14:.1f}" y1="{cy:.1f}" x2="{x+w-32:.1f}" y2="{cy:.1f}" stroke="{col}" stroke-width="1.8"/>']
    xs = [x + 42.0, x + 84.0, x + 126.0, x + 168.0]
    ops = [0.78, 0.56, 0.38, 0.22]
    fills = ["#4B6F91", "#4D7C64", "#B57B45", "#7D6B99"]
    for px, op, fc in zip(xs, ops, fills):
        elems.append(f'  <ellipse cx="{px:.1f}" cy="{cy:.1f}" rx="12.0" ry="26.0" fill="{fc}" fill-opacity="{op}" stroke="{fc}" stroke-width="1.2"/>')
    # Final composited pixel tile on right
    px_end = x + w - 34.0
    elems.append(f'  <rect x="{px_end:.1f}" y="{cy-14:.1f}" width="22.0" height="28.0" rx="3.0" fill="{col}" stroke="#1E293B" stroke-width="1.2"/>')
    return "\n".join(elems)


def _glyph_dual_loss(x: float, y: float, w: float, h: float, col: str) -> str:
    """Dual RGB + Depth loss convergence curves."""
    x0, y0, pw, ph = x + 18.0, y + 10.0, w - 36.0, h - 22.0
    elems = [
        f'  <line x1="{x0:.1f}" y1="{y0+ph:.1f}" x2="{x0+pw:.1f}" y2="{y0+ph:.1f}" stroke="#94A3B8" stroke-width="1.1"/>',
        f'  <line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x0:.1f}" y2="{y0+ph:.1f}" stroke="#94A3B8" stroke-width="1.1"/>',
    ]
    for idx, (c, decay, dash) in enumerate([(col, 3.2, ""), ("#4B6F91", 2.3, "4,2.5")]):
        pts = [(x0 + (i / 24.0) * pw, y0 + ph * (1.0 - (0.14 + 0.80 * math.exp(-decay * i / 24.0)))) for i in range(25)]
        d = "M " + " L ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        elems.append(f'  <path d="{d}" fill="none" stroke="{c}" stroke-width="1.8"{ds}/>')
    return "\n".join(elems)


def _glyph_density_ops(x: float, y: float, w: float, h: float, col: str) -> str:
    """Adaptive density control: Split (large -> 2 small) & Prune (faint -> removed)."""
    cy1, cy2 = y + h * 0.32, y + h * 0.72
    elems = [
        # Top row: Split 1 large Gaussian -> 2 smaller Gaussians
        f'  <ellipse cx="{x+52:.1f}" cy="{cy1:.1f}" rx="26.0" ry="12.0" fill="{col}" fill-opacity="0.24" stroke="{col}" stroke-width="1.3"/>',
        f'  <line x1="{x+86:.1f}" y1="{cy1:.1f}" x2="{x+124:.1f}" y2="{cy1:.1f}" stroke="#334155" stroke-width="1.5" marker-end="url(#arr)"/>',
        f'  <ellipse cx="{x+152:.1f}" cy="{cy1-6:.1f}" rx="15.0" ry="7.5" fill="{col}" fill-opacity="0.34" stroke="{col}" stroke-width="1.2"/>',
        f'  <ellipse cx="{x+182:.1f}" cy="{cy1+6:.1f}" rx="15.0" ry="7.5" fill="{col}" fill-opacity="0.34" stroke="{col}" stroke-width="1.2"/>',
        # Bottom row: Prune low-opacity Gaussian (dashed -> vector X)
        f'  <ellipse cx="{x+52:.1f}" cy="{cy2:.1f}" rx="22.0" ry="10.0" fill="#CBD5E1" fill-opacity="0.22" stroke="#94A3B8" stroke-width="1.2" stroke-dasharray="3,2"/>',
        f'  <line x1="{x+86:.1f}" y1="{cy2:.1f}" x2="{x+124:.1f}" y2="{cy2:.1f}" stroke="#334155" stroke-width="1.5" marker-end="url(#arr)"/>',
        f'  <circle cx="{x+164:.1f}" cy="{cy2:.1f}" r="11.0" fill="#FEE2E2" stroke="#B91C1C" stroke-width="1.3"/>',
        f'  <path d="M {x+159.5:.1f},{cy2-4.5:.1f} L {x+168.5:.1f},{cy2+4.5:.1f} M {x+168.5:.1f},{cy2-4.5:.1f} L {x+159.5:.1f},{cy2+4.5:.1f}" fill="none" stroke="#B91C1C" stroke-width="1.8" stroke-linecap="round"/>',
    ]
    return "\n".join(elems)


def build_svg() -> str:
    W, H = 1400.0, 686.0
    f_serif = css_font_stack("sci-serif")
    f_math = css_font_stack("sci-math")

    lines = svg_open(
        W,
        H,
        bg="#FFFFFF",
        title="3D Gaussian Splatting RGB-D SLAM Pipeline",
        desc="Pure-vector SCI Morandi method architecture for 3DGS-SLAM generated by FigCraft 2.1",
        slug="sci-3dgs-slam",
    )

    # 4 Morandi stage columns (x margins 24, stage width 318, gap 26 -> 24 + 4*318 + 3*26 + 24 = 1398 ≈ 1400)
    st_w = 318.0
    gap = 26.0
    x0 = 25.0
    st_y = 18.0
    st_h = 584.0
    sb_w = 282.0
    sb_h = 228.0
    sb1_y = st_y + 52.0
    sb2_y = sb1_y + sb_h + 44.0

    stages = [
        ("sand", "(a) RGB-D Input & Tracking", "A1 · RGB-D Keyframes", _glyph_rgbd_frustum, "I_t, D_t ∈ ℝ^{H×W}", "A2 · SE(3) Pose Tracking", _glyph_se3_trajectory, "T_t = argmin ℒ_{track}(T)"),
        ("blue", "(b) 3D Gaussian Scene Map", "B1 · 3D Gaussian Primitives", _glyph_3d_gaussians, "G_i = (μ_i, Σ_i, α_i, c_i)", "B2 · Jacobian Splatting", _glyph_splat_projection, "Σ′ = J W Σ W^{T} J^{T}"),
        ("sage", "(c) Differentiable Rasterizer", "C1 · 16×16 Tile Depth Sort", _glyph_tile_grid, "Tile frustum cull & z-sort", "C2 · Front-to-Back Blending", _glyph_alpha_blending, "Ĉ = Σ c_i α_i Π(1 − α_j)"),
        ("amber", "(d) Joint Map Optimization", "D1 · Photometric & Depth Loss", _glyph_dual_loss, "ℒ = λℒ_{rgb}  +  (1−λ)ℒ_D", "D2 · Adaptive Density Control", _glyph_density_ops, "Split / clone / prune {G_i}"),
    ]

    sb_centers: list[float] = []
    sb_edges: list[tuple[float, float]] = []
    for idx, (st_key, st_title, n1_t, g1_fn, f1, n2_t, g2_fn, f2) in enumerate(stages):
        st_x = x0 + idx * (st_w + gap)
        sb_x = st_x + (st_w - sb_w) / 2.0
        sb_cx = sb_x + sb_w / 2.0
        sb_centers.append(sb_cx)
        sb_edges.append((sb_x, sb_x + sb_w))
        pal = MORANDI_STAGES[st_key]

        lines.append(f'  <g id="stage-{st_key}">')
        lines.append(
            stage_box(
                st_x, st_y, st_w, st_h, st_title, pal["hdr"], pal["line"],
                hdr_h=34.0, header_pos="top", title_size=18.2, title_color="#1E293B",
                interior_fill="#FFFFFF", font=f_serif,
            )
        )
        # Top sub-box
        lines.append(sub_box(sb_x, sb1_y, sb_w, sb_h, n1_t, pal["line"], title_bg=pal["soft"], title_col=pal["dark"], hdr_h=30.0, title_size=17.2, font=f_serif))
        lines.append(g1_fn(sb_x + 12.0, sb1_y + 42.0, sb_w - 24.0, 126.0, pal["dark"]))
        lines.append(math_line(sb_cx, sb1_y + sb_h - 24.0, f1, size=18.0, fill="#1E293B", anchor="middle", font=f_math))

        # Intra-stage vertical wire
        mk_map = {"sand": "arr-sand", "blue": "arr-blue", "sage": "arr-sage", "amber": "arr-amb"}
        lines.append(wire_line(sb_cx, sb1_y + sb_h, sb_cx, sb2_y - 4.0, color=pal["dark"], marker=mk_map[st_key], width=2.0))

        # Bottom sub-box
        lines.append(sub_box(sb_x, sb2_y, sb_w, sb_h, n2_t, pal["line"], title_bg=pal["soft"], title_col=pal["dark"], hdr_h=30.0, title_size=17.2, font=f_serif))
        lines.append(g2_fn(sb_x + 12.0, sb2_y + 42.0, sb_w - 24.0, 126.0, pal["dark"]))
        lines.append(math_line(sb_cx, sb2_y + sb_h - 24.0, f2, size=18.0, fill="#1E293B", anchor="middle", font=f_math))
        lines.append("  </g>")

    # Inter-stage orthogonal bridges (A2 -> B1, B2 -> C1, C2 -> D1) running cleanly through vertical gaps!
    bridge_meta = [
        (0, 1, "T_t, P_t", MORANDI_STAGES["sand"]["dark"], "arr-sand"),
        (1, 2, "2D splats", MORANDI_STAGES["blue"]["dark"], "arr-blue"),
        (2, 3, "Î_t, D̂_t", MORANDI_STAGES["sage"]["dark"], "arr-sage"),
    ]
    lines.append('  <g id="bridges">')
    for src_i, dst_i, label_t, col, mk in bridge_meta:
        sx = sb_edges[src_i][1]
        sy = sb2_y + sb_h * 0.50
        dx = sb_edges[dst_i][0]
        dy = sb1_y + sb_h * 0.50
        mid_x = x0 + (src_i + 1) * st_w + src_i * gap + gap / 2.0
        lines.append(wire_ortho([(sx, sy), (mid_x, sy), (mid_x, dy), (dx - 3.0, dy)], color=col, marker=mk, width=2.0, radius=7.0))
        # Crisp white-backed math/text pill straddling the midpoint cleanly above stage boundary or middle corridor
        lines.append(
            badge_label(
                mid_x, (sy + dy) / 2.0, label_t.replace("_t", "ₜ"),
                color=col, bg="#FFFFFF", size=16.8, font=f_math,
            )
        )

    # Clean bottom feedback loop: D2 bottom -> dedicated bottom gutter (y = 648) -> B1/B2 map update
    fb_y = 648.0
    d2_cx = sb_centers[3]
    b_cx = sb_centers[1]
    fb_col = MORANDI_STAGES["amber"]["dark"]
    lines.append(
        wire_ortho(
            [(d2_cx, sb2_y + sb_h), (d2_cx, fb_y), (b_cx, fb_y), (b_cx, sb2_y + sb_h + 4.0)],
            color=fb_col, marker="arr-amb", width=2.0, dash="6,4", radius=9.0,
        )
    )
    lines.append(
        badge_label(
            (b_cx + d2_cx) / 2.0, fb_y, "Closed-loop map update: {Gᵢ} parameters & density",
            color=fb_col, bg="#FFFFFF", size=17.0, font=f_serif,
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

    lint = export_and_lint.lint_svg(svg_text, width_mm=180.0, strict_pure_vector=True, strict_font_floor=False)
    exp = export_and_lint.export_svg_files(svg_p, pdf_path=pdf_p, png_path=preview, scale=2.0, width_mm=180.0)
    audit_figure.strip_png_metadata(preview)
    with Image.open(preview) as im:
        pw, ph = im.size
    exp["png"] = {"file": "preview.png", "bytes": preview.stat().st_size, "width_px": pw, "height_px": ph, "scale": 2.0}

    manifest = {
        "engine": "FigCraft 2.1 SCI Morandi 3DGS-SLAM",
        "width_mm": 180.0,
        "files": ["figure.svg", "figure.pdf", "preview.png"],
        "lint": lint,
        "export": exp,
    }
    (HERE / "figure.manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    rec = audit_figure.init_audit(spec_out, preview, revision="r1", clean_metadata=False)
    (HERE / "audit.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    print(
        f"[3DGS-SLAM] lint_ok={lint['ok']} pure_vector={lint['pure_vector']} "
        f"min_body_pt={lint['min_body_print_font_pt']:.2f} warnings={len(lint['warnings'])}"
    )
    return 0 if lint["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
