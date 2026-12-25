# -*- coding: utf-8 -*-
"""24 parameterized pure-vector scientific micro-visual primitives for FigCraft 2.0.

Every glyph takes a unified bounding box (x, y, w, h) plus primary/accent colors
and stays strictly inside its box so sub-boxes never suffer clipping or collisions.
"""
from __future__ import annotations

import math
from typing import Any, Callable

from .svg_primitives import txt
from .typography import css_font_stack


def _line_path(pts: list[tuple[float, float]]) -> str:
    return "M " + " L ".join(f"{px:.1f},{py:.1f}" for px, py in pts)


# ---------------------------------------------------------------------------
# Time-Series & Signals (4)
# ---------------------------------------------------------------------------
def glyph_waveform(x: float, y: float, w: float, h: float, color: str = "#4B6F91", **kw: Any) -> str:
    """Multi-channel sensor waveform."""
    colors = kw.get("channels", [color, "#B89B78", "#4D7C64"])
    elems = [f'  <line x1="{x+4:.1f}" y1="{y+h-6:.1f}" x2="{x+w-4:.1f}" y2="{y+h-6:.1f}" stroke="#CBD5E1" stroke-width="0.9"/>']
    n = 36
    row_h = (h - 12) / max(1, len(colors))
    for idx, col in enumerate(colors):
        cy = y + 6 + row_h * (idx + 0.5)
        amp = row_h * 0.36
        pts = []
        for i in range(n + 1):
            t = i / n
            val = math.sin(2 * math.pi * (2.2 + 0.6 * idx) * t + idx * 1.1) * 0.65 + 0.35 * math.sin(2 * math.pi * 6.5 * t + idx)
            if idx == 0 and 0.68 < t < 0.80:
                val += 0.55 * math.sin((t - 0.68) / 0.12 * math.pi)
            pts.append((x + 5 + t * (w - 10), cy - val * amp))
        elems.append(f'  <path d="{_line_path(pts)}" fill="none" stroke="{col}" stroke-width="1.35" stroke-linejoin="round"/>')
    return "\n".join(elems)


def glyph_sliding_window(x: float, y: float, w: float, h: float, color: str = "#B89B78", **kw: Any) -> str:
    """Causal sliding window bracket over a continuous signal."""
    accent = kw.get("accent", "#2B4C6F")
    elems = [glyph_waveform(x, y + 4, w, h - 24, color=color, channels=[color, "#4B6F91"])]
    wx, ww = x + w * 0.42, w * 0.48
    elems.extend(
        [
            f'  <rect x="{wx:.1f}" y="{y+3:.1f}" width="{ww:.1f}" height="{h-24:.1f}" rx="2.5" fill="{accent}" fill-opacity="0.11" stroke="{accent}" stroke-width="1.2" stroke-dasharray="3.5,2.5"/>',
            f'  <line x1="{wx+ww:.1f}" y1="{y+2:.1f}" x2="{wx+ww:.1f}" y2="{y+h-20:.1f}" stroke="{accent}" stroke-width="1.5"/>',
            txt(wx + ww / 2, y + h - 3.0, "causal", size=13.7, fill=accent, anchor="middle", font=css_font_stack("sci-math")),
        ]
    )
    return "\n".join(elems)


def glyph_multichannel(x: float, y: float, w: float, h: float, color: str = "#4B6F91", **kw: Any) -> str:
    """Compact stacked multi-sensor strips with alignment tick."""
    return glyph_waveform(x, y, w, h, color=color, channels=["#B89B78", "#4B6F91", "#4D7C64", "#7D6B99"])


def glyph_rising_edge(x: float, y: float, w: float, h: float, color: str = "#B57B45", **kw: Any) -> str:
    """Online risk/score waveform crossing threshold tau with red first rising-edge alarm dot."""
    alert = kw.get("alert", "#B91C1C")
    x0, y0, pw, ph = x + 8, y + 6, w - 16, h - 18
    tau_y = y0 + ph * 0.36
    elems = [
        f'  <line x1="{x0:.1f}" y1="{y0+ph:.1f}" x2="{x0+pw:.1f}" y2="{y0+ph:.1f}" stroke="#94A3B8" stroke-width="1.0"/>',
        f'  <line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x0:.1f}" y2="{y0+ph:.1f}" stroke="#94A3B8" stroke-width="1.0"/>',
        f'  <line x1="{x0:.1f}" y1="{tau_y:.1f}" x2="{x0+pw:.1f}" y2="{tau_y:.1f}" stroke="{alert}" stroke-width="1.15" stroke-dasharray="3.5,2.5"/>',
    ]
    # Monotone non-decreasing risk trajectory consistent with R_t = max_{k<=t} g(p_k)
    raw = [0.12, 0.12, 0.18, 0.18, 0.25, 0.34, 0.44, 0.68, 0.78, 0.84, 0.88, 0.90]
    pts = [(x0 + i / (len(raw) - 1) * pw, y0 + ph * (1.0 - v)) for i, v in enumerate(raw)]
    elems.append(f'  <path d="{_line_path(pts)}" fill="none" stroke="{color}" stroke-width="1.65" stroke-linejoin="round"/>')
    # First rising-edge crossing at idx 7 (R_{t-1} < tau <= R_t)
    ax, ay = pts[7]
    elems.extend(
        [
            f'  <circle cx="{ax:.1f}" cy="{ay:.1f}" r="5.5" fill="#FEE2E2" stroke="{alert}" stroke-width="1.0"/>',
            f'  <circle cx="{ax:.1f}" cy="{ay:.1f}" r="2.7" fill="{alert}"/>',
            f'  <line x1="{ax:.1f}" y1="{ay+5.5:.1f}" x2="{ax:.1f}" y2="{y0+ph:.1f}" stroke="{alert}" stroke-width="0.9" stroke-dasharray="2,2"/>',
            txt(x0 + pw - 2, tau_y - 3, "τ", size=13.7, weight="700", style="italic", fill=alert, anchor="end", font=css_font_stack("sci-math")),
        ]
    )
    return "\n".join(elems)


# ---------------------------------------------------------------------------
# Deep Learning & Representations (5)
# ---------------------------------------------------------------------------
def glyph_tcn_3d(x: float, y: float, w: float, h: float, color: str = "#4B6F91", **kw: Any) -> str:
    """3D stacked translucent trapezoid encoder with internal dilated causal convolution tree."""
    fill = kw.get("fill", "#DCE8F4")
    bw, bh = min(w - 18, 96.0), min(h - 14, 48.0)
    bx, by = x + (w - bw) / 2.0 - 2.0, y + (h - bh) / 2.0 + 3.0
    elems = []
    for dx, dy, op in [(6.0, -4.5, 0.36), (3.0, -2.2, 0.64), (0.0, 0.0, 0.96)]:
        pts = f"{bx+dx:.1f},{by+dy:.1f} {bx+bw+dx:.1f},{by+dy+4.5:.1f} {bx+bw+dx:.1f},{by+bh+dy-4.5:.1f} {bx+dx:.1f},{by+bh+dy:.1f}"
        elems.append(f'  <polygon points="{pts}" fill="{fill}" fill-opacity="{op}" stroke="{color}" stroke-width="1.1"/>')
    # Dilated causal tree inside front face
    cx = bx + 14.0
    step = (bw - 28.0) / 3.0
    yb, ym, yt = by + bh - 8.5, by + bh * 0.50, by + 9.5
    for k in range(4):
        elems.append(f'  <circle cx="{cx+k*step:.1f}" cy="{yb:.1f}" r="1.9" fill="#FFFFFF" stroke="{color}" stroke-width="1.0"/>')
    for k in (1, 2, 3):
        elems.append(f'  <circle cx="{cx+k*step:.1f}" cy="{ym:.1f}" r="1.9" fill="#FFFFFF" stroke="{color}" stroke-width="1.0"/>')
    elems.append(f'  <circle cx="{cx+3*step:.1f}" cy="{yt:.1f}" r="2.3" fill="{color}"/>')
    for s, d in [(0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3)]:
        elems.append(f'  <line x1="{cx+s*step:.1f}" y1="{yb-2:.1f}" x2="{cx+d*step:.1f}" y2="{ym+2:.1f}" stroke="{color}" stroke-width="0.85"/>')
    for s in (1, 3):
        elems.append(f'  <line x1="{cx+s*step:.1f}" y1="{ym-2:.1f}" x2="{cx+3*step:.1f}" y2="{yt+2.3:.1f}" stroke="{color}" stroke-width="1.0"/>')
    return "\n".join(elems)


def glyph_tokens(x: float, y: float, w: float, h: float, color: str = "#4B6F91", **kw: Any) -> str:
    """Segmented latent/embedding token bar."""
    n = int(kw.get("n", 7))
    fills = kw.get("fills", ["#E9D9C5", "#B4C8DC", "#C2D8CA", "#CFC3DE", "#E8C39E", "#E2B8B4", "#B4C8DC"])
    gap = 2.0
    cw = (w - 12.0 - (n - 1) * gap) / n
    ch = min(22.0, h * 0.44)
    ty = y + (h - ch) / 2.0
    elems = []
    for i in range(n):
        tx = x + 6.0 + i * (cw + gap)
        elems.append(f'  <rect x="{tx:.1f}" y="{ty:.1f}" width="{cw:.1f}" height="{ch:.1f}" rx="1.8" fill="{fills[i%len(fills)]}" stroke="{color}" stroke-width="0.9"/>')
    return "\n".join(elems)


def glyph_layer_stack(x: float, y: float, w: float, h: float, color: str = "#4B6F91", **kw: Any) -> str:
    """Stacked encoder/transformer blocks."""
    n = int(kw.get("n", 3))
    fills = kw.get("fills", ["#EEF4FA", "#D8E6F3", "#B4C8DC"])
    bw = w - 24.0
    bh = min(14.0, (h - 14.0) / n - 3.0)
    elems = []
    start_y = y + (h - (n * bh + (n - 1) * 4.5)) / 2.0
    for i in range(n):
        by = start_y + i * (bh + 4.5)
        elems.append(f'  <rect x="{x+12:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2.5" fill="{fills[i%len(fills)]}" stroke="{color}" stroke-width="1.05"/>')
    return "\n".join(elems)


def glyph_attention_matrix(x: float, y: float, w: float, h: float, color: str = "#4B6F91", **kw: Any) -> str:
    """Multi-cell attention / similarity heatmap grid."""
    size = min(w - 16.0, h - 10.0)
    gx, gy = x + (w - size) / 2.0, y + (h - size) / 2.0
    n = int(kw.get("n", 5))
    cell = size / n
    palette = kw.get("shades", ["#F8FAFC", "#DBE7F3", "#B4C8DC", "#7FA0BF", "#4B6F91"])
    elems = []
    for r in range(n):
        for c in range(n):
            dist = abs(r - c)
            idx = max(0, len(palette) - 1 - dist - (1 if (r + c) % 3 == 0 and dist > 0 else 0))
            elems.append(f'  <rect x="{gx+c*cell:.1f}" y="{gy+r*cell:.1f}" width="{cell:.1f}" height="{cell:.1f}" fill="{palette[idx]}" stroke="#FFFFFF" stroke-width="0.8"/>')
    elems.append(f'  <rect x="{gx:.1f}" y="{gy:.1f}" width="{size:.1f}" height="{size:.1f}" fill="none" stroke="{color}" stroke-width="1.1"/>')
    return "\n".join(elems)


def glyph_feature_map(x: float, y: float, w: float, h: float, color: str = "#4D7C64", **kw: Any) -> str:
    """Stacked 2D feature map sheets."""
    sw, sh = min(w * 0.56, 56.0), min(h * 0.62, 42.0)
    sx, sy = x + (w - sw) / 2.0 - 6.0, y + (h - sh) / 2.0 + 5.0
    fills = ["#EFF7F2", "#D5E8DC", "#B6D6C3"]
    elems = []
    for i in range(3):
        dx, dy = i * 6.5, -i * 4.5
        elems.append(f'  <rect x="{sx+dx:.1f}" y="{sy+dy:.1f}" width="{sw:.1f}" height="{sh:.1f}" rx="2" fill="{fills[i]}" stroke="{color}" stroke-width="1.05"/>')
    return "\n".join(elems)


# ---------------------------------------------------------------------------
# Probability & Statistics (4)
# ---------------------------------------------------------------------------
def glyph_gaussian(x: float, y: float, w: float, h: float, color: str = "#4B6F91", **kw: Any) -> str:
    """Smooth Gaussian bell density with optional shaded tail."""
    shade = kw.get("shade", "right-tail")
    alert = kw.get("alert", "#B91C1C")
    x0, base_y, pw, ph = x + 8, y + h - 10, w - 16, h - 18
    cx = x0 + pw / 2.0
    n = 44
    pts = []
    tail_pts = []
    for i in range(n + 1):
        u = -3.0 + 6.0 * i / n
        px = cx + (u / 3.0) * (pw / 2.0)
        py = base_y - ph * math.exp(-0.5 * u * u)
        pts.append((px, py))
        if (shade == "right-tail" and u >= 1.25) or (shade == "left-tail" and u <= -1.25):
            tail_pts.append((px, py))
    d_line = _line_path(pts)
    d_fill = d_line + f" L {pts[-1][0]:.1f},{base_y:.1f} L {pts[0][0]:.1f},{base_y:.1f} Z"
    elems = [
        f'  <path d="{d_fill}" fill="{color}" fill-opacity="0.14" stroke="none"/>',
        f'  <path d="{d_line}" fill="none" stroke="{color}" stroke-width="1.5"/>',
        f'  <line x1="{x0:.1f}" y1="{base_y:.1f}" x2="{x0+pw:.1f}" y2="{base_y:.1f}" stroke="#94A3B8" stroke-width="1.0"/>',
    ]
    if tail_pts:
        dt = _line_path(tail_pts) + f" L {tail_pts[-1][0]:.1f},{base_y:.1f} L {tail_pts[0][0]:.1f},{base_y:.1f} Z"
        elems.append(f'  <path d="{dt}" fill="{alert}" fill-opacity="0.28" stroke="none"/>')
        elems.append(f'  <line x1="{tail_pts[0][0]:.1f}" y1="{tail_pts[0][1]:.1f}" x2="{tail_pts[0][0]:.1f}" y2="{base_y:.1f}" stroke="{alert}" stroke-width="1.1" stroke-dasharray="2.5,2"/>')
    return "\n".join(elems)


def glyph_skewed_bell(x: float, y: float, w: float, h: float, color: str = "#7D6B99", **kw: Any) -> str:
    """Skewed / heavy-tailed empirical density."""
    x0, base_y, pw, ph = x + 8, y + h - 10, w - 16, h - 18
    cx = x0 + pw / 2.0
    n = 44
    pts = []
    for i in range(n + 1):
        u = -3.0 + 6.0 * i / n
        val = 0.80 * math.exp(-0.5 * ((u + 0.45) / 0.82) ** 2) + 0.34 * math.exp(-0.5 * ((u - 1.15) / 0.72) ** 2)
        pts.append((cx + (u / 3.0) * (pw / 2.0), base_y - ph * val))
    d_line = _line_path(pts)
    d_fill = d_line + f" L {pts[-1][0]:.1f},{base_y:.1f} L {pts[0][0]:.1f},{base_y:.1f} Z"
    return "\n".join(
        [
            f'  <path d="{d_fill}" fill="{color}" fill-opacity="0.16" stroke="none"/>',
            f'  <path d="{d_line}" fill="none" stroke="{color}" stroke-width="1.5"/>',
            f'  <line x1="{x0:.1f}" y1="{base_y:.1f}" x2="{x0+pw:.1f}" y2="{base_y:.1f}" stroke="#94A3B8" stroke-width="1.0"/>',
        ]
    )


def glyph_bimodal(x: float, y: float, w: float, h: float, color: str = "#4D7C64", **kw: Any) -> str:
    """Nominal vs anomaly dual density curves with decision boundary."""
    c2 = kw.get("accent", "#B91C1C")
    x0, base_y, pw, ph = x + 8, y + h - 10, w - 16, h - 18
    n = 40
    p1, p2 = [], []
    for i in range(n + 1):
        u = -3.0 + 6.0 * i / n
        px = x0 + (i / n) * pw
        v1 = math.exp(-0.5 * ((u + 1.05) / 0.72) ** 2)
        v2 = 0.82 * math.exp(-0.5 * ((u - 1.15) / 0.78) ** 2)
        p1.append((px, base_y - ph * v1))
        p2.append((px, base_y - ph * v2))
    d1 = _line_path(p1)
    d2 = _line_path(p2)
    mid_x = x0 + pw * 0.52
    return "\n".join(
        [
            f'  <path d="{d1} L {p1[-1][0]:.1f},{base_y:.1f} L {p1[0][0]:.1f},{base_y:.1f} Z" fill="{color}" fill-opacity="0.18"/>',
            f'  <path d="{d2} L {p2[-1][0]:.1f},{base_y:.1f} L {p2[0][0]:.1f},{base_y:.1f} Z" fill="{c2}" fill-opacity="0.16"/>',
            f'  <path d="{d1}" fill="none" stroke="{color}" stroke-width="1.4"/>',
            f'  <path d="{d2}" fill="none" stroke="{c2}" stroke-width="1.4"/>',
            f'  <line x1="{mid_x:.1f}" y1="{y+8:.1f}" x2="{mid_x:.1f}" y2="{base_y:.1f}" stroke="#475569" stroke-width="1.05" stroke-dasharray="3,2"/>',
            f'  <line x1="{x0:.1f}" y1="{base_y:.1f}" x2="{x0+pw:.1f}" y2="{base_y:.1f}" stroke="#94A3B8" stroke-width="1.0"/>',
        ]
    )


def glyph_confidence_band(x: float, y: float, w: float, h: float, color: str = "#4B6F91", **kw: Any) -> str:
    """Mean trajectory with shaded pointwise uncertainty band."""
    x0, y0, pw, ph = x + 8, y + 6, w - 16, h - 14
    n = 24
    hi, mid, lo = [], [], []
    for i in range(n + 1):
        t = i / n
        mu = 0.22 + 0.56 * (1 - math.exp(-2.8 * t))
        band = 0.08 + 0.10 * t
        px = x0 + t * pw
        mid.append((px, y0 + ph * (1 - mu)))
        hi.append((px, y0 + ph * max(0.04, 1 - (mu + band))))
        lo.append((px, y0 + ph * min(0.96, 1 - (mu - band))))
    poly = _line_path(hi) + " L " + " L ".join(f"{px:.1f},{py:.1f}" for px, py in reversed(lo)) + " Z"
    return "\n".join(
        [
            f'  <line x1="{x0:.1f}" y1="{y0+ph:.1f}" x2="{x0+pw:.1f}" y2="{y0+ph:.1f}" stroke="#94A3B8" stroke-width="1.0"/>',
            f'  <line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x0:.1f}" y2="{y0+ph:.1f}" stroke="#94A3B8" stroke-width="1.0"/>',
            f'  <path d="{poly}" fill="{color}" fill-opacity="0.20" stroke="none"/>',
            f'  <path d="{_line_path(mid)}" fill="none" stroke="{color}" stroke-width="1.6"/>',
        ]
    )


# ---------------------------------------------------------------------------
# Spatial, Geometry & Physics (4)
# ---------------------------------------------------------------------------
def glyph_velocity_triangle(x: float, y: float, w: float, h: float, color: str = "#2B4C6F", **kw: Any) -> str:
    """Flow-matching / velocity residual triangle (target vs predicted vector)."""
    accent = kw.get("accent", "#A66A65")
    p0 = (x + 16, y + h - 14)
    p1 = (x + w - 18, y + 14)
    p2 = (x + w - 26, y + h - 22)
    return "\n".join(
        [
            f'  <line x1="{p0[0]:.1f}" y1="{p0[1]:.1f}" x2="{p1[0]:.1f}" y2="{p1[1]:.1f}" stroke="{color}" stroke-width="1.7" marker-end="url(#arr-blue)"/>',
            f'  <line x1="{p0[0]:.1f}" y1="{p0[1]:.1f}" x2="{p2[0]:.1f}" y2="{p2[1]:.1f}" stroke="#4D7C64" stroke-width="1.5" stroke-dasharray="3.5,2.5" marker-end="url(#arr-sage)"/>',
            f'  <line x1="{p2[0]:.1f}" y1="{p2[1]:.1f}" x2="{p1[0]:.1f}" y2="{p1[1]:.1f}" stroke="{accent}" stroke-width="1.5" marker-end="url(#arr-rose)"/>',
            f'  <circle cx="{p0[0]:.1f}" cy="{p0[1]:.1f}" r="3.2" fill="{color}"/>',
            txt((p1[0] + p2[0]) / 2 + 8, (p1[1] + p2[1]) / 2 + 4, "ℒ", size=13.7, weight="700", style="italic", fill=accent, font=css_font_stack("sci-math")),
        ]
    )


def glyph_trajectory(x: float, y: float, w: float, h: float, color: str = "#4B6F91", **kw: Any) -> str:
    """Smooth state-space trajectory with sampled waypoints."""
    pts = [
        (x + 14, y + h - 14),
        (x + w * 0.34, y + h * 0.62),
        (x + w * 0.62, y + h * 0.44),
        (x + w - 16, y + 14),
    ]
    d = f"M {pts[0][0]:.1f},{pts[0][1]:.1f} C {x+w*0.28:.1f},{y+h*0.20:.1f} {x+w*0.64:.1f},{y+h*0.78:.1f} {pts[-1][0]:.1f},{pts[-1][1]:.1f}"
    elems = [f'  <path d="{d}" fill="none" stroke="{color}" stroke-width="1.7" marker-end="url(#arr-blue)"/>']
    for px, py in pts[:-1]:
        elems.append(f'  <circle cx="{px:.1f}" cy="{py:.1f}" r="3.0" fill="#FFFFFF" stroke="{color}" stroke-width="1.3"/>')
    return "\n".join(elems)


def glyph_vector_field(x: float, y: float, w: float, h: float, color: str = "#4B6F91", **kw: Any) -> str:
    """2D directional vector field."""
    elems = []
    cols, rows = 4, 3
    for r in range(rows):
        for c in range(cols):
            cx = x + 16 + c * (w - 32) / (cols - 1)
            cy = y + 14 + r * (h - 28) / (rows - 1)
            ang = -0.45 + 0.18 * (c - 1.5) - 0.14 * (r - 1.0)
            dx, dy = math.cos(ang) * 10.5, math.sin(ang) * 10.5
            elems.append(f'  <line x1="{cx-dx/2:.1f}" y1="{cy-dy/2:.1f}" x2="{cx+dx/2:.1f}" y2="{cy+dy/2:.1f}" stroke="{color}" stroke-width="1.25"/>')
            elems.append(f'  <circle cx="{cx+dx/2:.1f}" cy="{cy+dy/2:.1f}" r="1.4" fill="{color}"/>')
    return "\n".join(elems)


def glyph_grid_sample(x: float, y: float, w: float, h: float, color: str = "#4D7C64", **kw: Any) -> str:
    """Structured spatial sampling grid with highlighted anchor cells."""
    gw, gh = w - 22.0, h - 16.0
    gx, gy = x + 11.0, y + 8.0
    cols, rows = 5, 3
    cw, ch = gw / cols, gh / rows
    elems = []
    for r in range(rows):
        for c in range(cols):
            hl = (r, c) in ((0, 1), (1, 2), (2, 3))
            fill = "#C2D8CA" if hl else "#FFFFFF"
            elems.append(f'  <rect x="{gx+c*cw:.1f}" y="{gy+r*ch:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="{fill}" stroke="#CBD5E1" stroke-width="0.9"/>')
            if hl:
                elems.append(f'  <circle cx="{gx+(c+0.5)*cw:.1f}" cy="{gy+(r+0.5)*ch:.1f}" r="2.2" fill="{color}"/>')
    elems.append(f'  <rect x="{gx:.1f}" y="{gy:.1f}" width="{gw:.1f}" height="{gh:.1f}" fill="none" stroke="{color}" stroke-width="1.1"/>')
    return "\n".join(elems)


# ---------------------------------------------------------------------------
# Analysis, Calibration & Decisions (5)
# ---------------------------------------------------------------------------
def glyph_heatmap_matrix(x: float, y: float, w: float, h: float, color: str = "#A66A65", **kw: Any) -> str:
    """K x K evaluation / LOFO matrix."""
    return glyph_attention_matrix(x, y, w, h, color=color, n=4, shades=["#FDF8F7", "#F2DCD9", "#E2B8B4", "#C98E89", "#A66A65"])


def glyph_bar_ablation(x: float, y: float, w: float, h: float, color: str = "#4B6F91", **kw: Any) -> str:
    """Compact ranked bar comparison with dashed threshold line."""
    accent = kw.get("accent", "#B57B45")
    vals = kw.get("values", [0.34, 0.48, 0.62, 0.78, 0.92])
    x0, y0, pw, ph = x + 10, y + 8, w - 20, h - 16
    bw = pw / len(vals) * 0.66
    step = pw / len(vals)
    elems = [f'  <line x1="{x0:.1f}" y1="{y0+ph:.1f}" x2="{x0+pw:.1f}" y2="{y0+ph:.1f}" stroke="#94A3B8" stroke-width="1.0"/>']
    for i, v in enumerate(vals):
        bh = ph * v
        bx = x0 + i * step + (step - bw) / 2.0
        col = accent if i == len(vals) - 1 else color
        op = "0.90" if i == len(vals) - 1 else f"{0.35 + 0.12*i:.2f}"
        elems.append(f'  <rect x="{bx:.1f}" y="{y0+ph-bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="1.5" fill="{col}" fill-opacity="{op}" stroke="{col}" stroke-width="0.9"/>')
    ty = y0 + ph * 0.30
    elems.append(f'  <line x1="{x0:.1f}" y1="{ty:.1f}" x2="{x0+pw:.1f}" y2="{ty:.1f}" stroke="#64748B" stroke-width="0.9" stroke-dasharray="3,2"/>')
    return "\n".join(elems)


def glyph_monotone_hazard(x: float, y: float, w: float, h: float, color: str = "#4D7C64", **kw: Any) -> str:
    """Monotone step-wise cumulative risk curve."""
    x0, y0, pw, ph = x + 10, y + 8, w - 20, h - 16
    steps = [0.10, 0.18, 0.30, 0.48, 0.66, 0.82, 0.93]
    pts = [(x0, y0 + ph * (1 - steps[0]))]
    for i in range(1, len(steps)):
        px = x0 + i / len(steps) * pw
        pts.append((px, pts[-1][1]))
        pts.append((px, y0 + ph * (1 - steps[i])))
    pts.append((x0 + pw, pts[-1][1]))
    d = _line_path(pts)
    fill = d + f" L {x0+pw:.1f},{y0+ph:.1f} L {x0:.1f},{y0+ph:.1f} Z"
    return "\n".join(
        [
            f'  <line x1="{x0:.1f}" y1="{y0+ph:.1f}" x2="{x0+pw:.1f}" y2="{y0+ph:.1f}" stroke="#94A3B8" stroke-width="1.0"/>',
            f'  <line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x0:.1f}" y2="{y0+ph:.1f}" stroke="#94A3B8" stroke-width="1.0"/>',
            f'  <path d="{fill}" fill="{color}" fill-opacity="0.16" stroke="none"/>',
            f'  <path d="{d}" fill="none" stroke="{color}" stroke-width="1.6"/>',
        ]
    )


def glyph_threshold_gate(x: float, y: float, w: float, h: float, color: str = "#B57B45", **kw: Any) -> str:
    """Decision diamond gate with pass/alert branches."""
    cx, cy = x + w / 2.0, y + h / 2.0
    rx, ry = min(w * 0.28, 34.0), min(h * 0.36, 20.0)
    pts = f"{cx:.1f},{cy-ry:.1f} {cx+rx:.1f},{cy:.1f} {cx:.1f},{cy+ry:.1f} {cx-rx:.1f},{cy:.1f}"
    return "\n".join(
        [
            f'  <polygon points="{pts}" fill="#FDF6EE" stroke="{color}" stroke-width="1.35"/>',
            txt(cx, cy + 4.0, "s ≥ τ?", size=13.7, weight="700", style="italic", fill=color, anchor="middle", font=css_font_stack("sci-math")),
        ]
    )


def glyph_calibration_curve(x: float, y: float, w: float, h: float, color: str = "#7D6B99", **kw: Any) -> str:
    """Reliability / calibration curve against dashed identity diagonal."""
    x0, y0, pw, ph = x + 12, y + 6, w - 24, h - 14
    pts = [(x0 + t * pw, y0 + ph * (1 - v)) for t, v in [(0.08, 0.06), (0.28, 0.24), (0.50, 0.52), (0.72, 0.76), (0.92, 0.94)]]
    elems = [
        f'  <rect x="{x0:.1f}" y="{y0:.1f}" width="{pw:.1f}" height="{ph:.1f}" fill="none" stroke="#CBD5E1" stroke-width="0.9"/>',
        f'  <line x1="{x0:.1f}" y1="{y0+ph:.1f}" x2="{x0+pw:.1f}" y2="{y0:.1f}" stroke="#94A3B8" stroke-width="1.0" stroke-dasharray="3,2"/>',
        f'  <path d="{_line_path(pts)}" fill="none" stroke="{color}" stroke-width="1.5"/>',
    ]
    for px, py in pts:
        elems.append(f'  <circle cx="{px:.1f}" cy="{py:.1f}" r="2.3" fill="#FFFFFF" stroke="{color}" stroke-width="1.2"/>')
    return "\n".join(elems)


# ---------------------------------------------------------------------------
# State, Control & Operators (4)
# ---------------------------------------------------------------------------
def glyph_padlock(x: float, y: float, w: float, h: float, color: str = "#2B4C6F", **kw: Any) -> str:
    """Vector frozen-parameters padlock icon."""
    s = min(w, h) / 26.0
    lx = x + (w - 20 * s) / 2.0
    ly = y + (h - 24 * s) / 2.0
    return "\n".join(
        [
            f'  <g transform="translate({lx:.1f},{ly:.1f}) scale({s:.3f})">',
            f'    <path d="M 4,10 V 5 A 6,6 0 0 1 16,5 V 10" fill="none" stroke="{color}" stroke-width="2.1"/>',
            f'    <rect x="1" y="10" width="18" height="14" rx="2.2" fill="#FFFFFF" stroke="{color}" stroke-width="1.6"/>',
            f'    <circle cx="10" cy="16" r="2.1" fill="{color}"/>',
            f'    <line x1="10" y1="18" x2="10" y2="21.2" stroke="{color}" stroke-width="1.6"/>',
            "  </g>",
        ]
    )


def glyph_gate_switch(x: float, y: float, w: float, h: float, color: str = "#B91C1C", **kw: Any) -> str:
    """Stop-gradient / conditional mask operator icon."""
    cx, cy, r = x + w / 2.0, y + h / 2.0, min(w, h) * 0.28
    d = r * 0.72
    return "\n".join(
        [
            f'  <line x1="{x+10:.1f}" y1="{cy:.1f}" x2="{cx-r-2:.1f}" y2="{cy:.1f}" stroke="#64748B" stroke-width="1.3"/>',
            f'  <line x1="{cx+r+2:.1f}" y1="{cy:.1f}" x2="{x+w-10:.1f}" y2="{cy:.1f}" stroke="#64748B" stroke-width="1.3" stroke-dasharray="3,2"/>',
            f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#FEE2E2" stroke="{color}" stroke-width="1.5"/>',
            f'  <line x1="{cx-d:.1f}" y1="{cy+d:.1f}" x2="{cx+d:.1f}" y2="{cy-d:.1f}" stroke="{color}" stroke-width="1.6"/>',
        ]
    )


def glyph_branch_merge(x: float, y: float, w: float, h: float, color: str = "#4D7C64", **kw: Any) -> str:
    """Dual-lane parallel merge / fusion node."""
    cx, cy, r = x + w * 0.62, y + h / 2.0, min(11.0, h * 0.24)
    y_top, y_bot = y + h * 0.28, y + h * 0.72
    return "\n".join(
        [
            f'  <path d="M {x+10:.1f},{y_top:.1f} H {x+w*0.36:.1f} L {cx-r:.1f},{cy-2:.1f}" fill="none" stroke="{color}" stroke-width="1.35"/>',
            f'  <path d="M {x+10:.1f},{y_bot:.1f} H {x+w*0.36:.1f} L {cx-r:.1f},{cy+2:.1f}" fill="none" stroke="{color}" stroke-width="1.35"/>',
            f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#EFF7F2" stroke="{color}" stroke-width="1.35"/>',
            f'  <line x1="{cx-r*0.5:.1f}" y1="{cy:.1f}" x2="{cx+r*0.5:.1f}" y2="{cy:.1f}" stroke="{color}" stroke-width="1.4"/>',
            f'  <line x1="{cx:.1f}" y1="{cy-r*0.5:.1f}" x2="{cx:.1f}" y2="{cy+r*0.5:.1f}" stroke="{color}" stroke-width="1.4"/>',
            f'  <line x1="{cx+r:.1f}" y1="{cy:.1f}" x2="{x+w-10:.1f}" y2="{cy:.1f}" stroke="{color}" stroke-width="1.4"/>',
        ]
    )


def glyph_check_cross(x: float, y: float, w: float, h: float, color: str = "#4D7C64", **kw: Any) -> str:
    """Vector pass/reject status pair (zero Unicode font risk)."""
    c_no = kw.get("alert", "#B91C1C")
    cy = y + h / 2.0
    x1, x2 = x + w * 0.34, x + w * 0.66
    return "\n".join(
        [
            f'  <circle cx="{x1:.1f}" cy="{cy:.1f}" r="10" fill="#EFF7F2" stroke="{color}" stroke-width="1.2"/>',
            f'  <path d="M {x1-4.5:.1f},{cy:.1f} L {x1-1.2:.1f},{cy+3.5:.1f} L {x1+5.0:.1f},{cy-4.0:.1f}" fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>',
            f'  <circle cx="{x2:.1f}" cy="{cy:.1f}" r="10" fill="#FEE2E2" stroke="{c_no}" stroke-width="1.2"/>',
            f'  <path d="M {x2-3.8:.1f},{cy-3.8:.1f} L {x2+3.8:.1f},{cy+3.8:.1f} M {x2+3.8:.1f},{cy-3.8:.1f} L {x2-3.8:.1f},{cy+3.8:.1f}" fill="none" stroke="{c_no}" stroke-width="1.6" stroke-linecap="round"/>',
        ]
    )


GLYPH_REGISTRY: dict[str, Callable[..., str]] = {
    "waveform": glyph_waveform,
    "sliding_window": glyph_sliding_window,
    "multichannel": glyph_multichannel,
    "rising_edge": glyph_rising_edge,
    "tcn_3d": glyph_tcn_3d,
    "tokens": glyph_tokens,
    "layer_stack": glyph_layer_stack,
    "attention_matrix": glyph_attention_matrix,
    "feature_map": glyph_feature_map,
    "gaussian": glyph_gaussian,
    "skewed_bell": glyph_skewed_bell,
    "bimodal": glyph_bimodal,
    "confidence_band": glyph_confidence_band,
    "velocity_triangle": glyph_velocity_triangle,
    "trajectory": glyph_trajectory,
    "vector_field": glyph_vector_field,
    "grid_sample": glyph_grid_sample,
    "heatmap_matrix": glyph_heatmap_matrix,
    "bar_ablation": glyph_bar_ablation,
    "monotone_hazard": glyph_monotone_hazard,
    "threshold_gate": glyph_threshold_gate,
    "calibration_curve": glyph_calibration_curve,
    "padlock": glyph_padlock,
    "gate_switch": glyph_gate_switch,
    "branch_merge": glyph_branch_merge,
    "check_cross": glyph_check_cross,
}


def glyph_names() -> list[str]:
    return list(GLYPH_REGISTRY.keys())


def render_glyph(name: str, x: float, y: float, w: float, h: float, color: str = "#4B6F91", **kwargs: Any) -> str:
    if name not in GLYPH_REGISTRY:
        raise KeyError(f"Unknown scientific glyph {name!r}; available: {glyph_names()}")
    return GLYPH_REGISTRY[name](x, y, w, h, color=color, **kwargs)
