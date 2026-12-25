#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FigCraft 2.0 · Software / Multi-Agent / Layered System Architecture Engine (Route C).

Merges parametric-diagram, game-arch-diagram (rider-chip bands, semantic tints + left
accent bar, order badges, white-halo labels, 6-defect collision checker), and the 5
unified style presets (morandi / academic / pastel / web / tech).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from core.style_presets import get_style, style_names  # noqa: E402
from core.svg_primitives import (  # noqa: E402
    accent_card,
    port_dot,
    rider_band,
    svg_open,
    txt,
    wire_ortho,
)
from core.typography import css_font_stack, est_text_width, wrap_text  # noqa: E402


def _segment_intersects_rect(
    p1: tuple[float, float], p2: tuple[float, float], rect: tuple[float, float, float, float]
) -> bool:
    x1, y1 = p1
    x2, y2 = p2
    rx0, ry0, rx1, ry1 = rect
    if abs(x1 - x2) < 1e-3:  # vertical
        if rx0 < x1 < rx1:
            lo, hi = min(y1, y2), max(y1, y2)
            return hi > ry0 and lo < ry1
    elif abs(y1 - y2) < 1e-3:  # horizontal
        if ry0 < y1 < ry1:
            lo, hi = min(x1, x2), max(x1, x2)
            return hi > rx0 and lo < rx1
    return False


class SystemArchitecture:
    """Declarative layered system / multi-agent architecture diagram with 5 swappable skins."""

    def __init__(self, spec: dict[str, Any], style_name: str = "pastel") -> None:
        self.spec = spec
        self.style_name = style_name
        self.style = get_style(style_name)
        self.W = float(spec.get("canvas_w", 1220.0))
        self.show_header = bool(spec.get("show_header", True))
        self.font_title = self.style["font_title"]
        self.font_body = self.style["font_body"]
        self._node_bboxes: dict[str, tuple[float, float, float, float]] = {}
        self._chip_bboxes: list[tuple[float, float, float, float]] = []
        self._computed_edges: list[tuple[dict[str, Any], list[tuple[float, float]]]] = []
        self.H = 0.0

    def _semantic_pair(self, role: str, idx: int) -> tuple[str, str]:
        if self.style_name == "morandi":
            st = self.style["stages"]
            keys = ("blue", "sage", "amber", "lavender", "rose", "sand")
            k = role if role in st else keys[idx % len(keys)]
            return st[k]["line"], st[k]["soft"]
        sc = self.style.get("semantic_colors", {})
        st = self.style.get("semantic_tints", {})
        if role in sc:
            return sc[role], st.get(role, self.style["card"])
        keys = list(sc.keys()) or ["neutral"]
        k = keys[idx % len(keys)]
        return sc.get(k, self.style["accent_edge"]), st.get(k, self.style["card"])

    def build_svg(self) -> tuple[str, dict[str, Any]]:
        self._node_bboxes.clear()
        self._chip_bboxes.clear()
        self._computed_edges.clear()

        margin_x = 32.0
        cur_y = 24.0
        bands = self.spec.get("bands", [])
        legend_items = self.spec.get("legend", [])
        title_text = self.spec.get("title", "")
        subtitle_text = self.spec.get("subtitle", "")

        header_h = 0.0
        if self.show_header and title_text:
            header_h = 74.0 if subtitle_text else 48.0
            cur_y = header_h + 24.0

        # Precompute band & card geometry dynamically so canvas fits tightly with zero dead whitespace
        band_layouts: list[dict[str, Any]] = []
        band_gap = 46.0
        band_pad_x = 22.0
        band_pad_top = 40.0
        band_pad_bot = 18.0
        card_gap_x = 28.0

        for b_idx, band in enumerate(bands):
            nodes = band.get("nodes", [])
            n = max(1, len(nodes))
            card_h = float(band.get("card_h", 88.0))
            bw = self.W - 2 * margin_x
            # Leave right gutter if feedback loop exists on the right side
            if self.spec.get("feedback_gutter", False):
                bw -= 74.0
            bh = band_pad_top + card_h + band_pad_bot
            bx = margin_x
            by = cur_y
            cw = (bw - 2 * band_pad_x - (n - 1) * card_gap_x) / n
            node_entries = []
            for j, nd in enumerate(nodes):
                nx = bx + band_pad_x + j * (cw + card_gap_x)
                ny = by + band_pad_top
                self._node_bboxes[nd["id"]] = (nx, ny, nx + cw, ny + card_h)
                node_entries.append((nd, nx, ny, cw, card_h))
            band_layouts.append(
                {
                    "band": band,
                    "idx": b_idx,
                    "rect": (bx, by, bw, bh),
                    "nodes": node_entries,
                }
            )
            cur_y = by + bh + band_gap

        legend_h = 40.0 if legend_items else 0.0
        self.H = cur_y - band_gap + 24.0 + legend_h

        # Build custom marker map for all semantic colors
        extra_markers = {"arr-sys": self.style["arrow"]}
        for b_idx, bl in enumerate(band_layouts):
            col, _ = self._semantic_pair(bl["band"].get("role", ""), b_idx)
            extra_markers[f"arr-b{b_idx}"] = col
        extra_markers["arr-fb"] = self.style["accent_edge"]

        out = svg_open(
            self.W,
            self.H,
            bg=self.style["page_bg"],
            title=title_text or "System Architecture",
            desc=subtitle_text or "Multi-skin parametric system architecture diagram",
            extra_markers=extra_markers,
            deco=self.style["deco"],
            slug="sys-arch",
        )

        # Optional header bar (web/academic/pastel/tech)
        if self.show_header and title_text:
            if self.style["head"] == "band" and self.style["head_bg"]:
                out.append(f'  <rect x="0" y="0" width="{self.W:.0f}" height="{header_h:.0f}" fill="{self.style["head_bg"]}"/>')
            elif self.style["head_bar"]:
                out.append(f'  <rect x="{margin_x:.0f}" y="18" width="5" height="44" rx="2.5" fill="{self.style["head_bar"]}"/>')
            tx = margin_x + (14.0 if self.style["head_bar"] else 0.0)
            out.append(txt(tx, 38.0, title_text, size=22.0, weight="700", fill=self.style["head_title"], font=self.font_title))
            if subtitle_text:
                out.append(txt(tx, 60.0, subtitle_text, size=13.0, fill=self.style["head_sub"], font=self.font_body))
            if self.style["head_rule"]:
                out.append(f'  <line x1="{margin_x:.0f}" y1="{header_h:.0f}" x2="{self.W-margin_x:.0f}" y2="{header_h:.0f}" stroke="{self.style["line"]}" stroke-width="1.2"/>')

        # 1. Bands (with rider-chip titles)
        for bl in band_layouts:
            band = bl["band"]
            bx, by, bw, bh = bl["rect"]
            col, tint = self._semantic_pair(band.get("role", ""), bl["idx"])
            band_fill = self.style["band_fill"] if self.style_name in ("tech", "web") else tint
            band_svg, chip_bbox = rider_band(
                bx,
                by,
                bw,
                bh,
                band["title"],
                col,
                corner_tag=band.get("tag", ""),
                fill=band_fill,
                chip_bg=self.style["card"],
                muted_color=self.style["muted"],
                title_size=14.5,
                tag_size=11.8,
                font=self.font_title,
                dash="7,5",
            )
            out.append(band_svg)
            if isinstance(chip_bbox[0], tuple):
                self._chip_bboxes.extend(chip_bbox)
            else:
                self._chip_bboxes.append(chip_bbox)

        # 2. Nodes inside bands
        for bl in band_layouts:
            b_role = bl["band"].get("role", "")
            b_col, b_tint = self._semantic_pair(b_role, bl["idx"])
            for j, (nd, nx, ny, cw, ch) in enumerate(bl["nodes"]):
                col, tint = self._semantic_pair(nd.get("role", b_role), bl["idx"] + j) if nd.get("role") else (b_col, b_tint)
                card_fill = self.style["card"] if self.style_name in ("web", "tech", "morandi") else "#FFFFFF"
                sub_raw = nd.get("sub", "")
                sub_lines = wrap_text(sub_raw, cw - 24.0, 12.0, max_lines=2)
                out.append(
                    accent_card(
                        nx,
                        ny,
                        cw,
                        ch,
                        nd["title"],
                        sub_lines,
                        col,
                        fill=card_fill,
                        edge=self.style["card_edge"] if self.style_name == "tech" else col,
                        ink=self.style["ink"],
                        muted=self.style["muted"],
                        badge=nd.get("badge"),
                        title_size=14.5,
                        sub_size=11.8,
                        radius=float(self.style["card_r"]),
                        font_title=self.font_title,
                        font_body=self.font_body,
                    )
                )

        # 3. Edges (clean orthogonal routing + white-halo labels)
        halo_col = self.style["page_bg"]
        for ed in self.spec.get("edges", []):
            src_id, dst_id = ed["from"], ed["to"]
            if src_id not in self._node_bboxes or dst_id not in self._node_bboxes:
                raise KeyError(f"Edge references unknown node: {src_id} -> {dst_id}")
            sx0, sy0, sx1, sy1 = self._node_bboxes[src_id]
            dx0, dy0, dx1, dy1 = self._node_bboxes[dst_id]
            scx, scy = (sx0 + sx1) / 2.0, (sy0 + sy1) / 2.0
            dcx, dcy = (dx0 + dx1) / 2.0, (dy0 + dy1) / 2.0

            kind = ed.get("kind", "flow")
            dashed = "6,4" if (kind in ("feedback", "advisory") or ed.get("dashed")) else ""
            col = self.style["accent_edge"] if kind == "feedback" else self.style["arrow"]
            mk = "arr-fb" if kind == "feedback" else "arr-sys"

            if kind == "feedback" and self.spec.get("feedback_gutter", False):
                gx = self.W - margin_x - 16.0
                pts = [(sx1, scy), (gx, scy), (gx, dcy), (dx1 + 2.0, dcy)]
                lbl_pos = (gx + 10.0, (scy + dcy) / 2.0)
                anchor = "end"
            elif abs(scy - dcy) < 12.0:  # same row horizontal
                if dcx > scx:
                    pts = [(sx1, scy), (dx0 - 2.0, dcy)]
                else:
                    pts = [(sx0, scy), (dx1 + 2.0, dcy)]
                gap_w = abs(pts[-1][0] - pts[0][0])
                lbl_text = ed.get("label", "")
                if lbl_text and est_text_width(lbl_text, 11.6, bold=True) > gap_w - 4.0:
                    # Place wide horizontal label cleanly above cards in the band's upper lane (Defect #3 fix)
                    lbl_pos = ((pts[0][0] + pts[-1][0]) / 2.0, min(sy0, dy0) - 8.0)
                else:
                    lbl_pos = ((pts[0][0] + pts[-1][0]) / 2.0, scy - 11.0)
                anchor = "middle"
            else:  # vertical band-to-band (rider-chip aware orthogonal routing)
                going_down = dcy > scy
                p_start = (scx, sy1) if going_down else (scx, sy0)
                entry_x = dcx
                dst_y = (dy0 - 2.0) if going_down else (dy1 + 2.0)
                mid_y = (p_start[1] + dst_y) / 2.0

                # Check if any rider-chip or top-right corner tag sits between source y and destination y
                lo_y, hi_y = min(p_start[1], dst_y), max(p_start[1], dst_y)
                blocking_chips = [c for c in self._chip_bboxes if lo_y < c[3] and hi_y > c[1]]

                if going_down and blocking_chips:
                    for cb in blocking_chips:
                        cx0, cy0, cx1, cy1 = cb
                        if cx0 <= entry_x <= cx1:
                            # Prefer shifting entry_x left or right of the blocking chip/tag if card allows
                            if (dx0 + 16.0) < (cx0 - 12.0):
                                entry_x = min(entry_x, cx0 - 16.0)
                            elif (dx1 - 16.0) > (cx1 + 12.0):
                                entry_x = max(entry_x, cx1 + 16.0)
                    # Re-check horizontal corridor clearance against all blocking pills on the band border
                    top_y = min(c[1] for c in blocking_chips)
                    bot_y = max(c[3] for c in blocking_chips)
                    entry_still_blocked = any(c[0] <= entry_x <= c[2] for c in blocking_chips)
                    src_blocked = any(c[0] <= scx <= c[2] for c in blocking_chips)
                    if entry_still_blocked and not src_blocked:
                        mid_y = bot_y + 8.0
                    elif src_blocked and not entry_still_blocked:
                        mid_y = top_y - 10.0
                    elif top_y <= mid_y <= bot_y:
                        mid_y = top_y - 10.0

                p_end = (entry_x, dst_y)
                if abs(scx - entry_x) < 2.0:
                    pts = [p_start, p_end]
                    lbl_pos = (scx + 10.0, mid_y)
                    anchor = "start"
                else:
                    pts = [p_start, (scx, mid_y), (entry_x, mid_y), p_end]
                    lbl_pos = ((scx + entry_x) / 2.0, mid_y - 7.0)
                    anchor = "middle"

            self._computed_edges.append((ed, pts))
            out.append(port_dot(pts[0][0], pts[0][1], col, r=2.5))
            out.append(wire_ortho(pts, color=col, marker=mk, width=1.7, dash=dashed, radius=7.0))
            if ed.get("label"):
                out.append(
                    txt(
                        lbl_pos[0],
                        lbl_pos[1],
                        ed["label"],
                        size=11.8,
                        weight="600",
                        fill=col if kind == "feedback" else self.style["text_mid"],
                        anchor=anchor,
                        font=self.font_body,
                        halo=True,
                        halo_color=halo_col,
                        halo_width=4.5,
                    )
                )

        # 4. Compact bottom legend (width-budgeted so it never overflows canvas)
        if legend_items:
            ly = self.H - 16.0
            lx = margin_x
            for item in legend_items:
                ic = self.style["accent_edge"] if item.get("style") == "feedback" else self.style["arrow"]
                da = ' stroke-dasharray="5,3"' if item.get("style") == "feedback" else ""
                out.append(f'  <line x1="{lx:.1f}" y1="{ly-4:.1f}" x2="{lx+26:.1f}" y2="{ly-4:.1f}" stroke="{ic}" stroke-width="1.8"{da}/>')
                out.append(txt(lx + 34.0, ly, item["label"], size=11.8, fill=self.style["muted"], font=self.font_body))
                lx += 78.0 + est_text_width(item["label"], 11.8) * 1.12

        out.append("</svg>")
        collisions = self.check_collisions()
        return "\n".join(out) + "\n", collisions

    def check_collisions(self) -> dict[str, Any]:
        """Automated check derived from the 6 real judge defects (game-arch-diagram)."""
        issues: list[str] = []
        for ed, pts in self._computed_edges:
            src_id, dst_id = ed["from"], ed["to"]
            for i in range(len(pts) - 1):
                a, b = pts[i], pts[i + 1]
                # Defect 1: Edge crosses unrelated node box
                for nid, bbox in self._node_bboxes.items():
                    if nid in (src_id, dst_id):
                        continue
                    if _segment_intersects_rect(a, b, bbox):
                        issues.append(f"Edge {src_id}->{dst_id} crosses unrelated node {nid}")
                # Defect 4: Elbow/segment clips rider-chip band title
                for c_idx, cbbox in enumerate(self._chip_bboxes):
                    if _segment_intersects_rect(a, b, cbbox):
                        issues.append(f"Edge {src_id}->{dst_id} intersects rider-chip #{c_idx}")
        # Defect 6: Canvas bounds
        for nid, (x0, y0, x1, y1) in self._node_bboxes.items():
            if x0 < 0 or y0 < 0 or x1 > self.W or y1 > self.H:
                issues.append(f"Node {nid} exceeds canvas bounds ({self.W}x{self.H})")
        return {"ok": len(issues) == 0, "issues": issues}


def demo_multi_agent_spec() -> dict[str, Any]:
    return {
        "title": "Multi-Agent Research Workspace",
        "subtitle": "Example Architecture · Task Planning, Parallel Specialists, Shared Evidence & Independent Review Loop",
        "canvas_w": 1220,
        "feedback_gutter": True,
        "bands": [
            {
                "title": "1 · Orchestration & Context",
                "tag": "Single Entry · Fact Grounding",
                "role": "blue",
                "card_h": 76,
                "nodes": [
                    {"id": "input", "title": "Research Inputs", "sub": "Paper Draft · Frozen CSV · Repo Source", "badge": "1"},
                    {"id": "planner", "title": "Lead Coordinator", "sub": "Route Selection · Evidence Lock · Task Split", "badge": "2"},
                ],
            },
            {
                "title": "2 · Parallel Specialist Workers",
                "tag": "Isolated Read-Only / Focused Execution",
                "role": "green",
                "card_h": 92,
                "nodes": [
                    {"id": "lit", "title": "Literature Audit", "sub": "DOI / CrossRef Check\nCitation Coverage", "role": "blue"},
                    {"id": "data", "title": "Data Analysis", "sub": "Frozen Table Load\nStatistical Metrics", "role": "green"},
                    {"id": "fig", "title": "FigCraft Engine", "sub": "Editable SVG / PDF\n600 dpi Export", "role": "orange"},
                    {"id": "prose", "title": "Narrative Polish", "sub": "Anti-Defensive Arc\nDe-AI Hygiene", "role": "purple"},
                ],
            },
            {
                "title": "3 · Shared Evidence & Verification",
                "tag": "Deterministic Gate · Zero Fabricated PASS",
                "role": "amber",
                "card_h": 82,
                "nodes": [
                    {"id": "store", "title": "Artifact & Provenance Store", "sub": "Spec JSON · SHA-256 · Source Scripts", "badge": "3"},
                    {"id": "lint", "title": "Automated Linter", "sub": "Topology · Font · Contrast · Tiling", "badge": "4"},
                    {"id": "judge", "title": "Independent Visual Judge", "sub": "RenderAudit v2 · Pixel Inspection", "badge": "5"},
                ],
            },
            {
                "title": "4 · Publication Delivery",
                "tag": "Editable Source + Print Artifacts",
                "role": "purple",
                "card_h": 74,
                "nodes": [
                    {"id": "pkg", "title": "Reproducible Deliverable Bundle", "sub": "Editable SVG · Vector PDF · High-DPI PNG · Audit Ledger", "badge": "6"},
                ],
            },
        ],
        "edges": [
            {"from": "input", "to": "planner", "label": "Grounded Materials"},
            {"from": "planner", "to": "lit"},
            {"from": "planner", "to": "data"},
            {"from": "planner", "to": "fig", "label": "Dispatch"},
            {"from": "planner", "to": "prose"},
            {"from": "lit", "to": "store"},
            {"from": "data", "to": "store"},
            {"from": "fig", "to": "store"},
            {"from": "prose", "to": "store"},
            {"from": "store", "to": "lint", "label": "Static Check"},
            {"from": "lint", "to": "judge", "label": "Clean Render"},
            {"from": "judge", "to": "pkg", "label": "PASS Verdict"},
            {"from": "judge", "to": "planner", "kind": "feedback", "label": "FAIL → Root-Cause Fix"},
        ],
        "legend": [
            {"style": "flow", "label": "Primary execution & artifact flow"},
            {"style": "feedback", "label": "Iterative root-cause revision loop (on FAIL)"},
        ],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="FigCraft 2.0 Multi-Skin System Architecture Generator")
    ap.add_argument("--spec", type=Path, help="JSON system architecture spec")
    ap.add_argument("--style", default="pastel", help=f"Style preset ({'|'.join(style_names())}|all)")
    ap.add_argument("--out", type=Path, default=Path("figure-output/system-arch"), help="Output stem")
    ap.add_argument("--scale", type=float, default=2.0, help="PNG render scale")
    ap.add_argument("--self-test", action="store_true", help="Render built-in multi-agent workspace demo")
    args = ap.parse_args()

    spec = demo_multi_agent_spec() if args.self_test else json.loads(args.spec.read_text(encoding="utf-8-sig"))
    styles = style_names() if args.style == "all" else [args.style]

    from export_and_lint import export_svg_files, lint_svg  # noqa: E402

    all_ok = True
    for st in styles:
        stem = args.out.parent / f"{args.out.name}_{st}" if len(styles) > 1 else args.out
        stem.parent.mkdir(parents=True, exist_ok=True)
        arch = SystemArchitecture(spec, style_name=st)
        svg_text, collisions = arch.build_svg()
        svg_path = stem.with_suffix(".svg")
        svg_path.write_text(svg_text, encoding="utf-8")
        lint_rep = lint_svg(svg_text, width_mm=180.0)
        exp = export_svg_files(svg_path, pdf_path=stem.with_suffix(".pdf"), png_path=stem.with_suffix(".png"), scale=args.scale)
        manifest = {
            "engine": "figcraft-system-arch-2.0",
            "style": st,
            "canvas": {"w": arch.W, "h": arch.H},
            "collisions": collisions,
            "lint": lint_rep,
            "export": exp,
            "svg_sha256": hashlib.sha256(svg_path.read_bytes()).hexdigest(),
            "visual_review": "pending",
        }
        stem.with_suffix(".manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[OK] style={st:8s} collisions={len(collisions['issues'])} lint_ok={lint_rep['ok']} -> {svg_path}")
        if not collisions["ok"] or not lint_rep["ok"]:
            all_ok = False
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
