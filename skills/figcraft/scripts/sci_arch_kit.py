#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FigCraft 2.0 · SCI Architecture Figure Engine (Route A Flagship).

Upgrades the 009 Morandi White-Interior + Bookend Symmetry standard with:
  - Print-width-driven typography (width_mm -> exact target pt in SVG units)
  - 4 layouts: bookend-12 (flagship 2x2x3), columns, two-row, layered
  - 26 parameterized pure-vector scientific micro-visual glyphs
  - Pure white (#FFFFFF) stage & sub-box interiors, zero top/bottom redundant banners
  - Dynamic channel calculation (zero hardcoded y=294) + clamped bridge labels
  - Built-in strict port-to-port topology validation
  - Stdlib-only SVG generation (cairosvg optional, lazy-imported on PDF/PNG export)
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from core.glyphs import GLYPH_REGISTRY, render_glyph  # noqa: E402
from core.style_presets import MORANDI_STAGES, STAGE_ORDER, get_style  # noqa: E402
from core.svg_primitives import (  # noqa: E402
    badge_label,
    esc,
    math_line,
    port_dot,
    stage_box,
    sub_box,
    svg_open,
    txt,
    wire_line,
    wire_ortho,
)
from core.typography import PrintScale, css_font_stack, est_text_width, wrap_text  # noqa: E402


STAGE_MARKER_MAP = {
    "sand": "arr-sand",
    "blue": "arr-blue",
    "sage": "arr-sage",
    "amber": "arr-amb",
    "rose": "arr-rose",
    "lavender": "arr-lav",
}


@dataclass
class NodeRect:
    node_id: str
    stage_id: str
    title: str
    x: float
    y: float
    w: float
    h: float
    glyph: str = ""
    glyph_kwargs: dict[str, Any] = field(default_factory=dict)
    formula: str = ""
    note: str = ""
    color_key: str = "blue"

    def port(self, side: str) -> tuple[float, float]:
        if side == "left":
            return (self.x, self.y + self.h / 2.0)
        if side == "right":
            return (self.x + self.w, self.y + self.h / 2.0)
        if side == "top":
            return (self.x + self.w / 2.0, self.y)
        if side == "bottom":
            return (self.x + self.w / 2.0, self.y + self.h)
        raise ValueError(f"Unknown port side: {side!r}")


@dataclass
class StageSpec:
    stage_id: str
    title: str
    color_key: str
    nodes: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class BridgeSpec:
    src: str  # e.g. "A3.right" or "A3"
    dst: str  # e.g. "B1.left" or "B1"
    label: str = ""
    color_key: str = "blue"
    dashed: bool = False
    lock: bool = False


class SCIFigure:
    """Declarative pure-vector SCI architecture figure builder."""

    def __init__(
        self,
        *,
        layout: str = "bookend-12",
        width_mm: float = 180.0,
        style: str = "morandi",
        title: str = "SCI Method Architecture",
        desc: str = "Pure-vector scientific architecture figure built with FigCraft 2.0",
        canvas_w: float | None = None,
        canvas_h: float | None = None,
    ) -> None:
        if layout not in ("bookend-12", "columns", "two-row", "layered"):
            raise ValueError(f"Unsupported SCI layout {layout!r}; use bookend-12|columns|two-row|layered")
        self.layout = layout
        self.width_mm = float(width_mm)
        self.style_name = style
        self.style = get_style(style)
        self.title = title
        self.desc = desc
        self.stages: list[StageSpec] = []
        self.bridges: list[BridgeSpec] = []
        self.custom_edges: list[BridgeSpec] = []

        # Default geometry chosen so print-driven typography lands cleanly at 6.5–8.5 pt @ 180 mm
        if layout == "bookend-12":
            self.W = canvas_w or 1160.0
            self.H = canvas_h or 640.0
        elif layout == "columns":
            self.W = canvas_w or 1120.0
            self.H = canvas_h or 440.0
        elif layout == "two-row":
            self.W = canvas_w or 1120.0
            self.H = canvas_h or 560.0
        else:  # layered
            self.W = canvas_w or 1080.0
            self.H = canvas_h or 560.0

        self.scale = PrintScale(width_mm=self.width_mm, canvas_w=self.W)
        # Print-calibrated font ramp: ALL body/title/label text guaranteed >= 6.0 pt @ width_mm
        min_body_svg = self.scale.pt_to_svg(6.05)
        self.f_stage = max(min_body_svg + 2.4, min(18.0, self.scale.pt_to_svg(7.5)))
        self.f_sub = max(min_body_svg + 0.4, min(16.0, self.scale.pt_to_svg(6.5)))
        self.f_math = max(min_body_svg + 0.1, min(15.2, self.scale.pt_to_svg(6.2)))
        self.f_note = max(min_body_svg, min(14.6, self.scale.pt_to_svg(6.05)))
        self.f_bridge = max(min_body_svg + 0.1, min(14.8, self.scale.pt_to_svg(6.15)))

        self.font_serif = css_font_stack("sci-serif", include_cjk=True)
        self.font_math = css_font_stack("sci-math", include_cjk=False)
        self._node_rects: dict[str, NodeRect] = {}
        self._stage_rects: dict[str, tuple[float, float, float, float]] = {}

    def add_stage(
        self,
        stage_id: str,
        title: str,
        color_key: str | None = None,
        nodes: list[dict[str, Any]] | None = None,
    ) -> StageSpec:
        ck = color_key or STAGE_ORDER[len(self.stages) % len(STAGE_ORDER)]
        if ck not in MORANDI_STAGES:
            raise KeyError(f"Unknown Morandi stage color {ck!r}; choose from {list(MORANDI_STAGES)}")
        st = StageSpec(stage_id=stage_id, title=title, color_key=ck, nodes=list(nodes or []))
        self.stages.append(st)
        return st

    def add_bridge(
        self,
        src: str,
        dst: str,
        label: str = "",
        *,
        color_key: str = "blue",
        dashed: bool = False,
        lock: bool = False,
    ) -> None:
        self.bridges.append(BridgeSpec(src=src, dst=dst, label=label, color_key=color_key, dashed=dashed, lock=lock))

    def connect(
        self,
        src: str,
        dst: str,
        label: str = "",
        *,
        color_key: str = "blue",
        dashed: bool = False,
        lock: bool = False,
    ) -> None:
        self.custom_edges.append(BridgeSpec(src=src, dst=dst, label=label, color_key=color_key, dashed=dashed, lock=lock))

    @classmethod
    def from_spec(cls, spec: dict[str, Any]) -> "SCIFigure":
        fig = cls(
            layout=spec.get("layout", "bookend-12"),
            width_mm=float(spec.get("width_mm", 180.0)),
            style=spec.get("style", "morandi"),
            title=spec.get("title", "SCI Method Architecture"),
            desc=spec.get("description", "Editable vector SCI architecture figure"),
            canvas_w=spec.get("canvas_w"),
            canvas_h=spec.get("canvas_h"),
        )
        for st in spec.get("stages", []):
            fig.add_stage(
                stage_id=st["id"],
                title=st["title"],
                color_key=st.get("color"),
                nodes=st.get("nodes", []),
            )
        for br in spec.get("bridges", []):
            fig.add_bridge(
                src=br["from"],
                dst=br["to"],
                label=br.get("label", ""),
                color_key=br.get("color", "blue"),
                dashed=bool(br.get("dashed", False)),
                lock=bool(br.get("lock", False)),
            )
        for ed in spec.get("edges", []):
            fig.connect(
                src=ed["from"],
                dst=ed["to"],
                label=ed.get("label", ""),
                color_key=ed.get("color", "blue"),
                dashed=bool(ed.get("dashed", False)),
                lock=bool(ed.get("lock", False)),
            )
        return fig

    def _draw_node_contents(self, nr: NodeRect) -> list[str]:
        pal = MORANDI_STAGES[nr.color_key]
        hdr_h = 26.0
        parts = [
            sub_box(
                nr.x,
                nr.y,
                nr.w,
                nr.h,
                nr.title,
                stroke=pal["line"],
                title_bg=pal["soft"],
                title_col=self.style["ink"],
                hdr_h=hdr_h,
                title_size=self.f_sub,
                font=self.font_serif,
            )
        ]
        inner_top = nr.y + hdr_h + 6.0
        inner_bot = nr.y + nr.h - 6.0
        avail_h = inner_bot - inner_top

        # Allocate vertical slots: glyph area, formula line, concise note lines
        note_lines = wrap_text(nr.note, nr.w - 14.0, self.f_note, max_lines=2) if nr.note else []
        formula_h = (self.f_math + 6.0) if nr.formula else 0.0
        note_h = len(note_lines) * (self.f_note * 1.28) + (4.0 if note_lines else 0.0)
        glyph_h = max(34.0, avail_h - formula_h - note_h - 4.0) if nr.glyph else 0.0

        cur_y = inner_top
        if nr.glyph:
            g_pad = 6.0
            parts.append(
                render_glyph(
                    nr.glyph,
                    nr.x + g_pad,
                    cur_y,
                    nr.w - 2 * g_pad,
                    glyph_h,
                    color=pal["line"],
                    fill=pal["hdr"],
                    **nr.glyph_kwargs,
                )
            )
            cur_y += glyph_h + 4.0

        if nr.formula:
            # Fit formula safely inside sub-box width while preserving >= 6.0 pt print floor
            clean_est = nr.formula.replace("_{", "").replace("^{", "").replace("}", "").replace("_", "").replace("^", "")
            f_sz = self.f_math
            ew = est_text_width(clean_est, f_sz)
            if ew > nr.w - 10.0 and ew > 0:
                f_sz = max(self.scale.pt_to_svg(6.02), f_sz * ((nr.w - 10.0) / ew))
            parts.append(
                math_line(
                    nr.x + nr.w / 2.0,
                    cur_y + f_sz * 0.94,
                    nr.formula,
                    size=f_sz,
                    weight="600",
                    fill=pal["dark"],
                    anchor="middle",
                    font=self.font_math,
                )
            )
            cur_y += formula_h + 2.0

        for idx, line_txt in enumerate(note_lines):
            parts.append(
                txt(
                    nr.x + nr.w / 2.0,
                    cur_y + (idx + 1) * (self.f_note * 1.18),
                    line_txt,
                    size=self.f_note,
                    fill=self.style["muted"],
                    anchor="middle",
                    font=self.font_serif,
                )
            )
        return parts

    def _compute_layout(self) -> tuple[list[tuple[StageSpec, tuple[float, float, float, float], str]], list[tuple[str, str, str]]]:
        """Compute exact stage and sub-box geometry plus intra-stage default edges."""
        self._node_rects.clear()
        self._stage_rects.clear()
        stage_placements: list[tuple[StageSpec, tuple[float, float, float, float], str]] = []
        auto_edges: list[tuple[str, str, str]] = []  # (src_port, dst_port, color_key)

        margin_x, margin_y = 14.0, 12.0
        hdr_h = 29.0

        if self.layout == "bookend-12":
            if len(self.stages) != 4:
                raise ValueError(f"bookend-12 requires exactly 4 stages, got {len(self.stages)}")
            mid_gap_x = 52.0
            mid_gap_y = 54.0
            sw = (self.W - 2 * margin_x - mid_gap_x) / 2.0
            sh = (self.H - 2 * margin_y - mid_gap_y) / 2.0
            coords = [
                (margin_x, margin_y, sw, sh, "top"),
                (margin_x + sw + mid_gap_x, margin_y, sw, sh, "top"),
                (margin_x, margin_y + sh + mid_gap_y, sw, sh, "bottom"),
                (margin_x + sw + mid_gap_x, margin_y + sh + mid_gap_y, sw, sh, "bottom"),
            ]
            for st, (sx, sy, w, h, hpos) in zip(self.stages, coords):
                if len(st.nodes) != 3:
                    raise ValueError(f"bookend-12 stage {st.stage_id!r} requires exactly 3 sub-boxes, got {len(st.nodes)}")
                stage_placements.append((st, (sx, sy, w, h), hpos))
                self._stage_rects[st.stage_id] = (sx, sy, w, h)
                pad_x = 12.0
                gap_x = 22.0
                bw = (w - 2 * pad_x - 2 * gap_x) / 3.0
                if hpos == "top":
                    ny = sy + hdr_h + 10.0
                    nh = h - hdr_h - 20.0
                else:
                    ny = sy + 10.0
                    nh = h - hdr_h - 20.0
                for idx, nd in enumerate(st.nodes):
                    nx = sx + pad_x + idx * (bw + gap_x)
                    nr = NodeRect(
                        node_id=nd["id"],
                        stage_id=st.stage_id,
                        title=nd["title"],
                        x=nx,
                        y=ny,
                        w=bw,
                        h=nh,
                        glyph=nd.get("glyph", ""),
                        glyph_kwargs=nd.get("glyph_kwargs", {}),
                        formula=nd.get("formula", ""),
                        note=nd.get("note", ""),
                        color_key=nd.get("color", st.color_key),
                    )
                    self._node_rects[nr.node_id] = nr
                auto_edges.append((f"{st.nodes[0]['id']}.right", f"{st.nodes[1]['id']}.left", st.color_key))
                auto_edges.append((f"{st.nodes[1]['id']}.right", f"{st.nodes[2]['id']}.left", st.color_key))

        elif self.layout == "columns":
            n_st = len(self.stages)
            if n_st < 2:
                raise ValueError("columns layout requires at least 2 stages")
            gap_x = 40.0
            sw = (self.W - 2 * margin_x - (n_st - 1) * gap_x) / n_st
            sh = self.H - 2 * margin_y
            for i, st in enumerate(self.stages):
                sx = margin_x + i * (sw + gap_x)
                sy = margin_y
                stage_placements.append((st, (sx, sy, sw, sh), "top"))
                self._stage_rects[st.stage_id] = (sx, sy, sw, sh)
                n_nd = max(1, len(st.nodes))
                pad_x, pad_y, gap_y = 14.0, 12.0, 18.0
                avail_h = sh - hdr_h - 2 * pad_y
                nh = (avail_h - (n_nd - 1) * gap_y) / n_nd
                nw = sw - 2 * pad_x
                for j, nd in enumerate(st.nodes):
                    ny = sy + hdr_h + pad_y + j * (nh + gap_y)
                    nr = NodeRect(
                        node_id=nd["id"],
                        stage_id=st.stage_id,
                        title=nd["title"],
                        x=sx + pad_x,
                        y=ny,
                        w=nw,
                        h=nh,
                        glyph=nd.get("glyph", ""),
                        glyph_kwargs=nd.get("glyph_kwargs", {}),
                        formula=nd.get("formula", ""),
                        note=nd.get("note", ""),
                        color_key=nd.get("color", st.color_key),
                    )
                    self._node_rects[nr.node_id] = nr
                    if j > 0:
                        auto_edges.append((f"{st.nodes[j-1]['id']}.bottom", f"{nd['id']}.top", st.color_key))

        elif self.layout == "two-row":
            if len(self.stages) != 2:
                raise ValueError(f"two-row layout requires 2 stages (top & bottom), got {len(self.stages)}")
            mid_gap_y = 52.0
            sw = self.W - 2 * margin_x
            sh = (self.H - 2 * margin_y - mid_gap_y) / 2.0
            for idx_st, (st, hpos) in enumerate(zip(self.stages, ("top", "bottom"))):
                sy = margin_y + idx_st * (sh + mid_gap_y)
                stage_placements.append((st, (margin_x, sy, sw, sh), hpos))
                self._stage_rects[st.stage_id] = (margin_x, sy, sw, sh)
                n_nd = max(1, len(st.nodes))
                pad_x, gap_x = 16.0, 26.0
                bw = (sw - 2 * pad_x - (n_nd - 1) * gap_x) / n_nd
                ny = (sy + hdr_h + 10.0) if hpos == "top" else (sy + 10.0)
                nh = sh - hdr_h - 20.0
                for j, nd in enumerate(st.nodes):
                    nx = margin_x + pad_x + j * (bw + gap_x)
                    nr = NodeRect(
                        node_id=nd["id"],
                        stage_id=st.stage_id,
                        title=nd["title"],
                        x=nx,
                        y=ny,
                        w=bw,
                        h=nh,
                        glyph=nd.get("glyph", ""),
                        glyph_kwargs=nd.get("glyph_kwargs", {}),
                        formula=nd.get("formula", ""),
                        note=nd.get("note", ""),
                        color_key=nd.get("color", st.color_key),
                    )
                    self._node_rects[nr.node_id] = nr
                    if j > 0:
                        auto_edges.append((f"{st.nodes[j-1]['id']}.right", f"{nd['id']}.left", st.color_key))

        else:  # layered
            n_st = len(self.stages)
            if n_st < 2:
                raise ValueError("layered layout requires at least 2 stages")
            gap_y = 28.0
            sw = self.W - 2 * margin_x
            sh = (self.H - 2 * margin_y - (n_st - 1) * gap_y) / n_st
            for idx_st, st in enumerate(self.stages):
                sy = margin_y + idx_st * (sh + gap_y)
                stage_placements.append((st, (margin_x, sy, sw, sh), "top"))
                self._stage_rects[st.stage_id] = (margin_x, sy, sw, sh)
                n_nd = max(1, len(st.nodes))
                pad_x, gap_x = 16.0, 22.0
                bw = (sw - 2 * pad_x - (n_nd - 1) * gap_x) / n_nd
                ny = sy + hdr_h + 8.0
                nh = sh - hdr_h - 16.0
                for j, nd in enumerate(st.nodes):
                    nx = margin_x + pad_x + j * (bw + gap_x)
                    nr = NodeRect(
                        node_id=nd["id"],
                        stage_id=st.stage_id,
                        title=nd["title"],
                        x=nx,
                        y=ny,
                        w=bw,
                        h=nh,
                        glyph=nd.get("glyph", ""),
                        glyph_kwargs=nd.get("glyph_kwargs", {}),
                        formula=nd.get("formula", ""),
                        note=nd.get("note", ""),
                        color_key=nd.get("color", st.color_key),
                    )
                    self._node_rects[nr.node_id] = nr
                    if j > 0:
                        auto_edges.append((f"{st.nodes[j-1]['id']}.right", f"{nd['id']}.left", st.color_key))

        return stage_placements, auto_edges

    def _parse_endpoint(self, spec: str, default_side: str) -> tuple[NodeRect, str]:
        if "." in spec:
            nid, side = spec.split(".", 1)
        else:
            nid, side = spec, default_side
        if nid not in self._node_rects:
            raise KeyError(f"Edge references unknown node {nid!r}; available: {list(self._node_rects)}")
        return self._node_rects[nid], side

    def _draw_bridge(self, br: BridgeSpec) -> list[str]:
        pal = MORANDI_STAGES.get(br.color_key, MORANDI_STAGES["blue"])
        col = pal["dark"]
        mk = STAGE_MARKER_MAP.get(br.color_key, "arr-blue")
        dash = "5,3" if br.dashed else ""

        src_nr, src_side = self._parse_endpoint(br.src, "right")
        dst_nr, dst_side = self._parse_endpoint(br.dst, "left")
        p1 = src_nr.port(src_side)
        p2 = dst_nr.port(dst_side)

        parts = [port_dot(p1[0], p1[1], col)]

        # Pull arrow tip back 2px from target border for crisp landing
        dx_tip = {"left": -2.0, "right": 2.0, "top": 0.0, "bottom": 0.0}[dst_side]
        dy_tip = {"left": 0.0, "right": 0.0, "top": -2.0, "bottom": 2.0}[dst_side]
        q2 = (p2[0] + dx_tip, p2[1] + dy_tip)

        if src_side == "right" and dst_side == "left" and abs(p1[1] - p2[1]) < 2.0:
            parts.append(wire_line(p1[0], p1[1], q2[0], q2[1], color=col, marker=mk, width=1.85, dash=dash))
            if br.label:
                mx = (p1[0] + p2[0]) / 2.0
                clean_lbl = br.label.replace("_{", "").replace("^{", "").replace("}", "").replace("_", "").replace("^", "")
                lbl_sz = max(self.scale.pt_to_svg(6.02), self.f_bridge)
                tw = est_text_width(clean_lbl, lbl_sz, bold=True)
                bw = max(36.0, tw + 16.0)
                bh = lbl_sz + 9.0
                parts.append(f'  <rect x="{mx - bw/2:.1f}" y="{p1[1] - 18.0 - bh/2:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="3.0" fill="#FFFFFF" stroke="{col}" stroke-width="0.95"/>')
                parts.append(
                    math_line(
                        mx,
                        p1[1] - 18.0 + lbl_sz * 0.32,
                        br.label,
                        size=lbl_sz,
                        weight="700",
                        fill=col,
                        anchor="middle",
                        font=self.font_math,
                    )
                )
        elif src_side == "bottom" and dst_side == "top":
            # Compute clean horizontal corridor halfway between upper stage bottom and lower stage top
            st_src = self._stage_rects[src_nr.stage_id]
            st_dst = self._stage_rects[dst_nr.stage_id]
            corridor_y = (st_src[1] + st_src[3] + st_dst[1]) / 2.0
            pts = [p1, (p1[0], corridor_y), (q2[0], corridor_y), q2]
            parts.append(wire_ortho(pts, color=col, marker=mk, width=1.85, dash=dash, radius=7.0))
            if br.label:
                cx = self.W / 2.0 if abs(p1[0] - q2[0]) > 200 else (p1[0] + q2[0]) / 2.0
                lock_svg = ""
                icon_w = 0.0
                if br.lock:
                    tw = est_text_width(br.label, self.f_bridge, bold=True)
                    bw = min(self.W - 24.0, tw + 18.0 + 22.0)
                    rx = max(12.0, min(self.W - 12.0 - bw, cx - bw / 2.0))
                    lock_svg = render_glyph("padlock", rx + 6.0, corridor_y - 10.0, 18.0, 20.0, color=col)
                    icon_w = 18.0
                parts.append(
                    badge_label(
                        cx,
                        corridor_y,
                        br.label,
                        color=col,
                        size=self.f_bridge,
                        canvas_w=self.W,
                        font=self.font_math,
                        leading_icon_svg=lock_svg,
                        icon_w=icon_w,
                    )
                )
        else:
            mx = (p1[0] + q2[0]) / 2.0
            my = (p1[1] + q2[1]) / 2.0
            pts = [p1, (mx, p1[1]), (mx, q2[1]), q2] if src_side in ("left", "right") else [p1, (p1[0], my), (q2[0], my), q2]
            parts.append(wire_ortho(pts, color=col, marker=mk, width=1.75, dash=dash, radius=6.0))
            if br.label:
                parts.append(badge_label(mx, my - 14.0, br.label, color=col, size=self.f_bridge - 0.6, canvas_w=self.W, font=self.font_math))
        return parts

    def resolve_topology(self) -> dict[str, Any]:
        """Single source of truth for resolved nodes & edges (shared by build_svg, validate_topology, and RenderAudit)."""
        stage_placements, auto_edges = self._compute_layout()
        active_bridges: list[BridgeSpec] = list(self.bridges)
        if not active_bridges and self.layout == "bookend-12":
            n = [st.nodes for st in self.stages]
            active_bridges = [
                BridgeSpec(f"{n[0][2]['id']}.right", f"{n[1][0]['id']}.left", "z", color_key=self.stages[1].color_key),
                BridgeSpec(f"{n[1][2]['id']}.bottom", f"{n[2][0]['id']}.top", "Transfer trained weights θ", color_key=self.stages[1].color_key, dashed=True, lock=True),
                BridgeSpec(f"{n[2][2]['id']}.right", f"{n[3][0]['id']}.left", "s_t", color_key=self.stages[3].color_key),
            ]

        edges: list[dict[str, str]] = []
        idx = 0
        for s_port, d_port, ckey in auto_edges:
            idx += 1
            sn, ss = self._parse_endpoint(s_port, "right")
            dn, ds = self._parse_endpoint(d_port, "left")
            edges.append({"id": f"edge_{idx:02d}", "from": sn.node_id, "to": dn.node_id, "src_port": f"{sn.node_id}.{ss}", "dst_port": f"{dn.node_id}.{ds}", "kind": "intra"})
        for br in active_bridges:
            idx += 1
            sn, ss = self._parse_endpoint(br.src, "right")
            dn, ds = self._parse_endpoint(br.dst, "left")
            edges.append({"id": f"edge_{idx:02d}", "from": sn.node_id, "to": dn.node_id, "src_port": f"{sn.node_id}.{ss}", "dst_port": f"{dn.node_id}.{ds}", "kind": "bridge"})
        for ed in self.custom_edges:
            idx += 1
            sn, ss = self._parse_endpoint(ed.src, "right")
            dn, ds = self._parse_endpoint(ed.dst, "left")
            edges.append({"id": f"edge_{idx:02d}", "from": sn.node_id, "to": dn.node_id, "src_port": f"{sn.node_id}.{ss}", "dst_port": f"{dn.node_id}.{ds}", "kind": "custom"})

        return {
            "stage_placements": stage_placements,
            "auto_edges": auto_edges,
            "active_bridges": active_bridges,
            "nodes": list(self._node_rects.keys()),
            "edges": edges,
        }

    def validate_topology(self) -> dict[str, Any]:
        """Run strict machine-checkable topology invariants on the unified resolved graph."""
        resolved = self.resolve_topology()
        nodes = resolved["nodes"]
        edges = resolved["edges"]
        all_pairs = [(e["from"], e["to"]) for e in edges]

        adj: dict[str, list[str]] = {nid: [] for nid in nodes}
        indeg: dict[str, int] = {nid: 0 for nid in nodes}
        for u, v in all_pairs:
            adj[u].append(v)
            indeg[v] += 1

        issues: list[str] = []
        roots = [nid for nid, deg in indeg.items() if deg == 0]
        if not roots:
            issues.append("No entry node (all nodes have in-degree >= 1).")
        visited: set[str] = set()
        stack = list(roots[:1]) if roots else []
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            stack.extend(adj[cur])
        unreachable = [nid for nid in nodes if nid not in visited]
        if unreachable:
            issues.append(f"Unreachable/island nodes from entry: {unreachable}")

        if self.layout == "bookend-12":
            if len(nodes) != 12 or len(set(nodes)) != 12:
                issues.append(f"bookend-12 requires exactly 12 unique nodes, got {len(nodes)}")
            if len(edges) != 11:
                issues.append(f"bookend-12 strict single chain requires exactly 11 edges, got {len(edges)}")
            # Verify exact canonical single chain matching declared stage/node order
            ordered = [nd["id"] for st in self.stages for nd in st.nodes]
            expected_chain = [(ordered[i], ordered[i + 1]) for i in range(len(ordered) - 1)]
            if all_pairs != expected_chain and set(all_pairs) != set(expected_chain):
                issues.append(f"bookend-12 edges deviate from strict single chain {expected_chain}")
            # Verify cross-stage bridges use exact canonical ports
            expected_bridge_ports = {
                (f"{ordered[2]}.right", f"{ordered[3]}.left"),
                (f"{ordered[5]}.bottom", f"{ordered[6]}.top"),
                (f"{ordered[8]}.right", f"{ordered[9]}.left"),
            }
            actual_bridge_ports = {(e["src_port"], e["dst_port"]) for e in edges if e["kind"] == "bridge"}
            if actual_bridge_ports != expected_bridge_ports:
                issues.append(f"bookend-12 bridge ports mismatch: expected {sorted(expected_bridge_ports)}, got {sorted(actual_bridge_ports)}")

        return {
            "ok": len(issues) == 0,
            "layout": self.layout,
            "node_count": len(nodes),
            "edge_count": len(edges),
            "entry_nodes": roots,
            "issues": issues,
        }

    def build_svg(self) -> str:
        resolved = self.resolve_topology()
        stage_placements = resolved["stage_placements"]
        auto_edges = resolved["auto_edges"]
        active_bridges = resolved["active_bridges"]
        out = svg_open(
            self.W,
            self.H,
            bg="#FFFFFF",
            title=self.title,
            desc=self.desc,
            slug="sci-arch",
        )

        # 1. Outer stage containers (pure white interior + flush matte Morandi header)
        for st, (sx, sy, sw, sh), hpos in stage_placements:
            pal = MORANDI_STAGES[st.color_key]
            out.append(
                stage_box(
                    sx,
                    sy,
                    sw,
                    sh,
                    st.title,
                    pal["hdr"],
                    pal["line"],
                    hdr_h=29.0,
                    header_pos=hpos,
                    title_size=self.f_stage,
                    title_color=self.style["ink"],
                    interior_fill="#FFFFFF",
                    font=self.font_serif,
                )
            )

        # 2. Sub-boxes + embedded scientific micro-visuals
        for nr in self._node_rects.values():
            out.extend(self._draw_node_contents(nr))

        # 3. Intra-stage port-to-port wires
        for src_p, dst_p, ckey in auto_edges:
            pal = MORANDI_STAGES[ckey]
            mk = STAGE_MARKER_MAP[ckey]
            sn, ss = self._parse_endpoint(src_p, "right")
            dn, ds = self._parse_endpoint(dst_p, "left")
            p1, p2 = sn.port(ss), dn.port(ds)
            dx_tip = {"left": -2.0, "right": 2.0, "top": 0.0, "bottom": 0.0}[ds]
            dy_tip = {"left": 0.0, "right": 0.0, "top": -2.0, "bottom": 2.0}[ds]
            out.append(port_dot(p1[0], p1[1], pal["dark"]))
            out.append(wire_line(p1[0], p1[1], p2[0] + dx_tip, p2[1] + dy_tip, color=pal["dark"], marker=mk, width=1.65))

        # 4. Cross-stage bridges & custom edges
        for br in active_bridges:
            out.extend(self._draw_bridge(br))
        for ed in self.custom_edges:
            out.extend(self._draw_bridge(ed))

        out.append("</svg>")
        return "\n".join(out) + "\n"

    def export(
        self,
        out_stem: Path,
        *,
        png_scale: float = 2.5,
        dpi: int | None = None,
        run_lint: bool = True,
    ) -> dict[str, Any]:
        out_stem = Path(out_stem)
        out_stem.parent.mkdir(parents=True, exist_ok=True)
        svg_text = self.build_svg()
        topo = self.validate_topology()
        svg_path = out_stem.with_suffix(".svg")
        svg_path.write_text(svg_text, encoding="utf-8")

        from export_and_lint import export_svg_files, lint_svg  # noqa: E402

        lint_report = lint_svg(svg_text, width_mm=self.width_mm) if run_lint else {"ok": True, "errors": [], "warnings": []}
        exp = export_svg_files(
            svg_path,
            pdf_path=out_stem.with_suffix(".pdf"),
            png_path=out_stem.with_suffix(".png"),
            scale=png_scale,
            width_mm=self.width_mm,
            dpi=dpi,
        )
        manifest = {
            "engine": "figcraft-sci-arch-2.0",
            "layout": self.layout,
            "style": self.style_name,
            "width_mm": self.width_mm,
            "canvas": {"w": self.W, "h": self.H},
            "topology": topo,
            "lint": lint_report,
            "export": exp,
            "svg_sha256": hashlib.sha256(svg_path.read_bytes()).hexdigest(),
            "visual_review": "pending",
        }
        out_stem.with_suffix(".manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return manifest


def demo_bookend12_spec() -> dict[str, Any]:
    return {
        "layout": "bookend-12",
        "width_mm": 180,
        "style": "morandi",
        "title": "Temporal Learning and Calibrated Online Risk Assessment",
        "description": "Four-stage pure-vector SCI method architecture with strict port-to-port dataflow.",
        "stages": [
            {
                "id": "A",
                "title": "(a) Causal Signal Encoding",
                "color": "sand",
                "nodes": [
                    {"id": "A1", "title": "A1. Multi-Sensor Input", "glyph": "waveform", "formula": "X_{1:t} ∈ ℝ^{T×C}", "note": "Aligned telemetry channels"},
                    {"id": "A2", "title": "A2. Causal Windowing", "glyph": "sliding_window", "formula": "W_t = [t−L+1, t]", "note": "Zero future leakage"},
                    {"id": "A3", "title": "A3. Latent Tokenization", "glyph": "tokens", "formula": "u_t = φ(W_t) ∈ ℝ^d", "note": "Channel-wise embeddings"},
                ],
            },
            {
                "id": "B",
                "title": "(b) Temporal Representation Learning",
                "color": "blue",
                "nodes": [
                    {"id": "B1", "title": "B1. Dilated 3D TCN", "glyph": "tcn_3d", "formula": "h_t = f_θ(u_t)", "note": "Multi-scale receptive field"},
                    {"id": "B2", "title": "B2. Channel Attention", "glyph": "attention_matrix", "formula": "A = Softmax(QKᵀ/√d)", "note": "Structured dependencies"},
                    {"id": "B3", "title": "B3. Flow Velocity Loss", "glyph": "velocity_triangle", "formula": "ℒ = 𝔼‖v_θ − v*‖²", "note": "Nominal dynamics target"},
                ],
            },
            {
                "id": "C",
                "title": "(c) Online Causal Inference",
                "color": "sage",
                "nodes": [
                    {"id": "C1", "title": "C1. Frozen Encoder", "glyph": "layer_stack", "formula": "θ* fixed online", "note": "Deterministic forward pass"},
                    {"id": "C2", "title": "C2. Residual Density", "glyph": "bimodal", "formula": "r_t = ‖ŷ_t − y_t‖₂", "note": "Nominal vs shift separation"},
                    {"id": "C3", "title": "C3. Standardized Score", "glyph": "gaussian", "formula": "s_t = (r_t − μ)/σ", "note": "Upper-tail anomaly score"},
                ],
            },
            {
                "id": "D",
                "title": "(d) Calibrated Risk & Alerting",
                "color": "amber",
                "nodes": [
                    {"id": "D1", "title": "D1. Tail Calibration", "glyph": "calibration_curve", "formula": "p_t = 1 − F(s_t)", "note": "Empirical upper-tail p-value"},
                    {"id": "D2", "title": "D2. Monotone Risk", "glyph": "monotone_hazard", "formula": "R_t = max_{k≤t} g(p_k)", "note": "Running maximum risk"},
                    {"id": "D3", "title": "D3. Rising-Edge Alert", "glyph": "rising_edge", "formula": "a_t = 1[R_{t−1} < τ ≤ R_t]", "note": "First-crossing trigger"},
                ],
            },
        ],
        "bridges": [
            {"from": "A3.right", "to": "B1.left", "label": "u_t", "color": "blue"},
            {"from": "B3.bottom", "to": "C1.top", "label": "Freeze trained weights θ* for online inference", "color": "blue", "dashed": True, "lock": True},
            {"from": "C3.right", "to": "D1.left", "label": "s_t", "color": "amber"},
        ],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="FigCraft 2.0 SCI Architecture Figure Generator")
    ap.add_argument("--spec", type=Path, help="JSON architecture specification")
    ap.add_argument("--layout", choices=["bookend-12", "columns", "two-row", "layered"], help="Override layout")
    ap.add_argument("--width-mm", type=float, help="Target printed width in mm (default 180)")
    ap.add_argument("--scale", type=float, default=2.5, help="PNG preview scale (default 2.5)")
    ap.add_argument("--dpi", type=int, default=None, help="Optional print DPI (overrides scale)")
    ap.add_argument("--out", type=Path, default=Path("figure-output/sci-arch"), help="Output file stem")
    ap.add_argument("--self-test", action="store_true", help="Render built-in bookend-12 demo & verify topology/lint")
    ap.add_argument("--list-glyphs", action="store_true", help="List available scientific micro-visual glyphs")
    args = ap.parse_args()

    if args.list_glyphs:
        for name in sorted(GLYPH_REGISTRY):
            print(name)
        return 0

    if args.self_test:
        spec = demo_bookend12_spec()
        if args.layout:
            spec["layout"] = args.layout
        if args.width_mm:
            spec["width_mm"] = args.width_mm
        fig = SCIFigure.from_spec(spec)
        manifest = fig.export(args.out, png_scale=args.scale, dpi=args.dpi)
        print(
            f"[SELF-TEST] layout={manifest['layout']} topo_ok={manifest['topology']['ok']} "
            f"lint_ok={manifest['lint']['ok']} errors={len(manifest['lint']['errors'])} "
            f"warnings={len(manifest['lint']['warnings'])} out={args.out}.svg"
        )
        return 0 if (manifest["topology"]["ok"] and manifest["lint"]["ok"]) else 1

    if not args.spec:
        ap.error("Provide --spec <file.json> or --self-test")
    spec = json.loads(args.spec.read_text(encoding="utf-8-sig"))
    if args.layout:
        spec["layout"] = args.layout
    if args.width_mm:
        spec["width_mm"] = args.width_mm
    fig = SCIFigure.from_spec(spec)
    manifest = fig.export(args.out, png_scale=args.scale, dpi=args.dpi)
    print(f"[OK] Generated {args.out}.svg (topo_ok={manifest['topology']['ok']}, lint_ok={manifest['lint']['ok']})")
    return 0 if manifest["topology"]["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
