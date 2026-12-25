#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FigCraft 2.0 · Unified SVG Static Linter (SVG001–SVG012) & Pure-Vector Exporter.

Combines 009's render_svg_to_sci.py with tile-safe browser inline-HTML fallback pages
and cross-platform unit/attribute-order-safe SVG parsing.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import sys
from typing import Any
import xml.etree.ElementTree as ET

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from core.typography import PrintScale, check_cjk_support  # noqa: E402

_UNIT_TO_PX = {"": 1.0, "px": 1.0, "pt": 96.0 / 72.0, "mm": 96.0 / 25.4, "cm": 96.0 / 2.54, "in": 96.0}
_MATH_CHARS = set("∈λθ‖±ε≥≤τ∧∨⊗𝔼ℒ𝒩𝕀ℝ∑∫ΔΣΩ")


def parse_length(raw: str | None) -> float | None:
    if not raw:
        return None
    m = re.match(r"^\s*([\d.]+)\s*(px|pt|mm|cm|in|)\s*$", raw)
    if not m:
        return None
    return float(m.group(1)) * _UNIT_TO_PX[m.group(2)]


def extract_svg_dims(root: ET.Element) -> tuple[float | None, float | None]:
    w = parse_length(root.attrib.get("width"))
    h = parse_length(root.attrib.get("height"))
    vb = root.attrib.get("viewBox")
    if vb:
        parts = [float(p) for p in re.split(r"[\s,]+", vb.strip()) if p]
        if len(parts) == 4:
            if w is None:
                w = parts[2]
            if h is None:
                h = parts[3]
    return w, h


def lint_svg(
    svg_text: str,
    *,
    width_mm: float = 180.0,
    strict_pure_vector: bool = False,
    strict_font_floor: bool = False,
) -> dict[str, Any]:
    """Run static checks SVG001–SVG012 against an SVG string."""
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    def err(code: str, msg: str) -> None:
        errors.append({"code": code, "message": msg})

    def warn(code: str, msg: str) -> None:
        warnings.append({"code": code, "message": msg})

    # SVG001: Valid XML & viewBox
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as exc:
        err("SVG001", f"Invalid XML: {exc}")
        return {
            "ok": False,
            "pure_vector": False,
            "dimensions": {"width": None, "height": None, "width_mm": width_mm},
            "min_print_font_pt": None,
            "errors": errors,
            "warnings": warnings,
        }

    if not root.tag.endswith("svg"):
        err("SVG001", f"Root tag is {root.tag!r}, expected <svg>")
    vb_min_x, vb_min_y = 0.0, 0.0
    vb_raw = root.attrib.get("viewBox")
    if not vb_raw:
        warn("SVG001", "Missing viewBox attribute on <svg>; scaling may be inconsistent.")
    else:
        vb_parts = [float(p) for p in re.split(r"[\s,]+", vb_raw.strip()) if p]
        if len(vb_parts) == 4:
            vb_min_x, vb_min_y = vb_parts[0], vb_parts[1]

    w, h = extract_svg_dims(root)
    scale = PrintScale(width_mm=width_mm, canvas_w=w or 1000.0)

    # Collect IDs & references (SVG002 / SVG007)
    ids: set[str] = set()
    marker_ids: set[str] = set()
    marker_refs: set[str] = set()
    dup_ids: list[str] = []
    refs: set[str] = set()
    all_texts: list[str] = []
    has_raster = False
    min_font_pt: float | None = None
    min_body_pt: float | None = None

    def _extract_font_size(elem: ET.Element) -> float | None:
        fs_attr = elem.attrib.get("font-size")
        if fs_attr:
            return parse_length(fs_attr)
        st_attr = elem.attrib.get("style", "")
        m_fs = re.search(r"font-size\s*:\s*([\d.]+\s*(?:px|pt|mm|cm|in|)?)", st_attr)
        return parse_length(m_fs.group(1)) if m_fs else None

    def _transform_scale_factor(transform_str: str) -> tuple[float, bool]:
        """Parse SVG transform chain into effective minimum scale factor (factor, fully_parsed)."""
        if not transform_str.strip():
            return 1.0, True
        factor = 1.0
        pos = 0
        for m in re.finditer(r"([a-zA-Z]+)\s*\(([^)]*)\)", transform_str):
            if transform_str[pos : m.start()].strip(", \t\r\n"):
                return factor, False
            pos = m.end()
            fn = m.group(1).lower()
            nums = [float(x) for x in re.split(r"[\s,]+", m.group(2).strip()) if x]
            if fn == "scale":
                if len(nums) == 1:
                    factor *= abs(nums[0])
                elif len(nums) >= 2:
                    factor *= min(abs(nums[0]), abs(nums[1]))
                else:
                    return factor, False
            elif fn == "matrix" and len(nums) == 6:
                a, b, c, d = nums[0], nums[1], nums[2], nums[3]
                sx = (a * a + b * b) ** 0.5
                sy = (c * c + d * d) ** 0.5
                factor *= min(sx, sy)
            elif fn in ("translate", "rotate"):
                continue
            else:
                return factor, False
        if transform_str[pos:].strip(", \t\r\n"):
            return factor, False
        return factor, True

    def _walk(el: ET.Element, inherited_fs: float | None, acc_scale: float, scale_known: bool) -> None:
        nonlocal has_raster, min_font_pt, min_body_pt
        tag = el.tag.split("}")[-1]
        local_fs = _extract_font_size(el)
        cur_fs = local_fs if local_fs is not None else inherited_fs
        tf_factor, tf_ok = _transform_scale_factor(el.attrib.get("transform", ""))
        cur_scale = acc_scale * tf_factor
        cur_scale_known = scale_known and tf_ok

        eid = el.attrib.get("id")
        if eid:
            if eid in ids:
                dup_ids.append(eid)
            ids.add(eid)
            if tag == "marker":
                marker_ids.add(eid)

        for attr, val in el.attrib.items():
            for m in re.finditer(r"url\(#([^)]+)\)", val):
                refs.add(m.group(1))
                if attr in ("marker-start", "marker-mid", "marker-end"):
                    marker_refs.add(m.group(1))
            if attr.endswith("href") and val.startswith("#"):
                refs.add(val[1:])
            # SVG005: external network URLs
            if any(tok in val for tok in ("fonts.googleapis.com", "http://", "https://")) and attr not in ("xmlns",):
                if not val.startswith("http://www.w3.org/"):
                    warn("SVG005", f"External URL reference in <{tag} {attr}>: {val[:80]}")

        if tag == "image":
            has_raster = True
            msg = "Embedded <image> raster element found (figure is hybrid-vector, not pure vector)."
            if strict_pure_vector:
                err("SVG008", msg)
            else:
                warn("SVG008", msg)

        if tag == "filter":
            warn("SVG009", "SVG <filter> element found; CairoSVG has limited filter support (prefer flat borders).")
        if "paint-order" in el.attrib or "paint-order" in el.attrib.get("style", ""):
            warn("SVG009", f"<{tag}> uses SVG2 paint-order (CairoSVG paints stroke over fill); use two-pass text halo.")

        if tag == "foreignObject":
            warn("SVG010", "<foreignObject> found; CairoSVG ignores HTML foreignObject (use browser backend or pure SVG).")

        if tag == "text":
            txt_full = "".join(el.itertext())
            all_texts.append(txt_full)
            anchor = el.attrib.get("text-anchor", "")
            style_attr = el.attrib.get("style", "")
            has_tspan = any(c.tag.split("}")[-1] == "tspan" for c in el)
            # SVG003: CairoSVG centered tspan bug
            if has_tspan and (anchor == "middle" or "text-anchor:middle" in style_attr.replace(" ", "")):
                err("SVG003", f"CairoSVG pitfall: text-anchor='middle' with nested <tspan> in {txt_full[:40]!r}")

            # SVG004: Font & raw LaTeX / symbol checks
            ff = el.attrib.get("font-family", "")
            if "Georgia" in ff:
                warn("SVG004", f"Georgia lacks Unicode math glyphs on Windows ({txt_full[:30]!r}); use Cambria Math.")
            if any(c in _MATH_CHARS for c in txt_full) and "Times New Roman" in ff and "Cambria" not in ff and "STIX" not in ff:
                warn("SVG004", f"Times New Roman without math fallback on math text {txt_full[:30]!r}")
            if "✓" in txt_full or "✕" in txt_full or "✗" in txt_full:
                warn("SVG004", f"Unicode check/cross glyph in {txt_full[:30]!r}; prefer vector <path> icons.")
            if re.search(r"\\(?:frac|mathbb|mathcal|alpha|beta|theta|tau|sum|int)\b", txt_full) or "_{" in txt_full or "^{" in txt_full:
                err("SVG004", f"Raw LaTeX markup leaked into visible SVG text: {txt_full[:50]!r}")

            # SVG011: Printed font-size floor (accounts for inherited font-size & ancestor scale transforms!)
            if w and txt_full.strip():
                is_script = el.attrib.get("data-math-role") in ("sub", "sup")
                floor_pt = 6.0 if strict_font_floor else (4.8 if is_script else 6.0)
                if not cur_scale_known and strict_font_floor:
                    err("SVG011", f"Text {txt_full[:25]!r} has unresolvable ancestor transform under strict font floor.")
                if cur_fs is None:
                    if strict_font_floor:
                        err("SVG011", f"Text {txt_full[:25]!r} has no explicit or inherited font-size under strict font floor.")
                else:
                    eff_fs = cur_fs * cur_scale
                    pt = scale.svg_to_pt(eff_fs)
                    if min_font_pt is None or pt < min_font_pt:
                        min_font_pt = pt
                    if not is_script and (min_body_pt is None or pt < min_body_pt):
                        min_body_pt = pt
                    if pt < floor_pt:
                        msg = f"Text {txt_full[:25]!r} renders at {pt:.2f} pt when printed at {width_mm:.0f} mm (<{floor_pt:.1f} pt)."
                        if strict_font_floor:
                            err("SVG011", msg)
                        else:
                            warn("SVG011", msg)
                for child in el:
                    if child.tag.split("}")[-1] == "tspan":
                        cfs = _extract_font_size(child) or cur_fs
                        if cfs is not None:
                            cpt = scale.svg_to_pt(cfs * cur_scale)
                            if min_font_pt is None or cpt < min_font_pt:
                                min_font_pt = cpt
                            c_floor = 6.0 if strict_font_floor else 4.8
                            if cpt < c_floor:
                                msg = f"<tspan> {(''.join(child.itertext()))[:25]!r} renders at {cpt:.2f} pt (<{c_floor:.1f} pt)."
                                if strict_font_floor:
                                    err("SVG011", msg)
                                else:
                                    warn("SVG011", msg)

            # SVG012: Text anchor coordinate within viewBox sanity check
            if w and h and abs(cur_scale - 1.0) < 1e-6 and not el.attrib.get("transform"):
                tx = parse_length(el.attrib.get("x"))
                ty = parse_length(el.attrib.get("y"))
                if tx is not None and (tx < vb_min_x - 2 or tx > vb_min_x + w + 2):
                    warn("SVG012", f"Text {txt_full[:25]!r} x={tx:.1f} falls outside viewBox width.")
                if ty is not None and (ty < vb_min_y - 2 or ty > vb_min_y + h + 2):
                    warn("SVG012", f"Text {txt_full[:25]!r} y={ty:.1f} falls outside viewBox height.")

        # SVG006: Basic negative/overflow coordinate guard on untransformed rects (respecting viewBox min-x/min-y)
        if tag == "rect" and w and h and abs(cur_scale - 1.0) < 1e-6 and not el.attrib.get("transform"):
            rx = parse_length(el.attrib.get("x", "0"))
            ry = parse_length(el.attrib.get("y", "0"))
            rw = parse_length(el.attrib.get("width", "0"))
            rh = parse_length(el.attrib.get("height", "0"))
            if rx is not None and ry is not None and rw is not None and rh is not None:
                if rx < vb_min_x - 2 or ry < vb_min_y - 2 or (rx + rw) > vb_min_x + w + 2 or (ry + rh) > vb_min_y + h + 2:
                    warn("SVG006", f"<rect x={rx:.1f} y={ry:.1f} w={rw:.1f} h={rh:.1f}> extends outside {w:.0f}x{h:.0f} viewBox.")

        for child in el:
            _walk(child, cur_fs, cur_scale, cur_scale_known)

    _walk(root, None, 1.0, True)

    if dup_ids:
        err("SVG002", f"Duplicate element IDs: {sorted(set(dup_ids))}")
    missing_refs = sorted(r for r in refs if r not in ids)
    if missing_refs:
        err("SVG002", f"Unresolved internal #id references: {missing_refs}")
    bad_markers = sorted(r for r in marker_refs if r in ids and r not in marker_ids)
    if bad_markers:
        err("SVG007", f"Marker reference points to non-<marker> element(s): {bad_markers}")

    cjk_ok, cjk_warns = check_cjk_support(all_texts)
    if not cjk_ok:
        for cw in cjk_warns:
            warn("SVG004", cw)

    return {
        "ok": len(errors) == 0,
        "pure_vector": not has_raster,
        "dimensions": {"width": w, "height": h, "width_mm": width_mm},
        "min_print_font_pt": min_font_pt,
        "min_body_print_font_pt": min_body_pt,
        "errors": errors,
        "warnings": warnings,
    }


def write_browser_export_pages(svg_path: Path, out_dir: Path, halves: bool = False) -> list[str]:
    """Generate tile-safe inline-HTML browser export pages (attribute-order & unit safe)."""
    svg_text = svg_path.read_text(encoding="utf-8")
    body = svg_text.split("?>", 1)[1].lstrip() if svg_text.startswith("<?xml") else svg_text
    root = ET.fromstring(body)
    w, h = extract_svg_dims(root)
    if not w or not h:
        raise ValueError("Cannot determine SVG width/height for browser export pages.")

    tpl = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<style>html,body{{margin:0;padding:0;background:#fff;overflow:hidden}}"
        "svg{{display:block;width:{w}px;height:{h}px}}</style></head>"
        "<body style='width:{w}px;height:{h}px;overflow:hidden'>{inner}</body></html>"
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = svg_path.stem
    written: list[str] = []

    p1 = out_dir / f"{stem}@1x.html"
    p1.write_text(tpl.format(w=round(w), h=round(h), inner=body), encoding="utf-8")
    written.append(str(p1))

    w2, h2 = round(w * 2), round(h * 2)
    p2 = out_dir / f"{stem}@2x.html"
    p2.write_text(tpl.format(w=w2, h=h2, inner=body), encoding="utf-8")
    written.append(str(p2))

    if halves or h2 > 2160:
        half = h2 // 2
        pt = out_dir / f"{stem}@2x_top.html"
        pb = out_dir / f"{stem}@2x_bot.html"
        pt.write_text(tpl.format(w=w2, h=half, inner=f"<div style='width:{w2}px;height:{h2}px'>{body}</div>"), encoding="utf-8")
        pb.write_text(
            tpl.format(w=w2, h=half, inner=f"<div style='width:{w2}px;height:{h2}px;transform:translateY(-{half}px)'>{body}</div>"),
            encoding="utf-8",
        )
        written.extend([str(pt), str(pb)])
    return written


def export_svg_files(
    svg_path: Path,
    *,
    pdf_path: Path | None = None,
    png_path: Path | None = None,
    scale: float = 2.5,
    width_mm: float | None = None,
    dpi: int | None = None,
) -> dict[str, Any]:
    """Export SVG to PDF and PNG via CairoSVG, degrading gracefully if CairoSVG is missing."""
    result: dict[str, Any] = {"backend": "none", "pdf": None, "png": None, "notes": []}
    try:
        import cairosvg
    except Exception as exc:
        result["notes"].append(f"cairosvg unavailable ({exc}); kept editable SVG only. Use --browser-pages for browser fallback.")
        return result

    result["backend"] = "cairosvg"
    svg_text = svg_path.read_text(encoding="utf-8")
    root = ET.fromstring(svg_text)
    w, _ = extract_svg_dims(root)

    if pdf_path:
        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        pdf_kw: dict[str, Any] = {"url": str(svg_path), "write_to": str(pdf_path)}
        if width_mm and w:
            # CairoSVG maps 96 SVG px -> 72 PDF pt (1 inch), so output_width = width_mm/25.4 * 96 yields exact width_mm PDF
            pdf_kw["output_width"] = width_mm / 25.4 * 96.0
        cairosvg.svg2pdf(**pdf_kw)
        pdf_info: dict[str, Any] = {"file": pdf_path.name, "bytes": pdf_path.stat().st_size}
        if width_mm:
            pdf_info["target_width_mm"] = width_mm
        result["pdf"] = pdf_info

    if png_path:
        png_path.parent.mkdir(parents=True, exist_ok=True)
        kwargs: dict[str, Any] = {"url": str(svg_path), "write_to": str(png_path)}
        if width_mm and dpi and w:
            kwargs["output_width"] = round(width_mm / 25.4 * dpi)
        else:
            kwargs["scale"] = scale
        cairosvg.svg2png(**kwargs)
        info: dict[str, Any] = {"file": png_path.name, "bytes": png_path.stat().st_size}
        try:
            from PIL import Image
            with Image.open(png_path) as im:
                info["width_px"], info["height_px"] = im.size
        except Exception:
            pass
        result["png"] = info
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description="Lint SVG (SVG001–SVG012) and export vector PDF + high-DPI PNG")
    ap.add_argument("--svg", required=True, type=Path, help="Input SVG path")
    ap.add_argument("--pdf", type=Path, help="Output PDF path (default: <stem>.pdf)")
    ap.add_argument("--png", type=Path, help="Output PNG path (default: <stem>.png)")
    ap.add_argument("--width-mm", type=float, default=180.0, help="Target printed width in mm (default 180)")
    ap.add_argument("--scale", type=float, default=2.5, help="PNG preview scale (default 2.5)")
    ap.add_argument("--dpi", type=int, default=None, help="Target print DPI (computes exact pixel width from --width-mm)")
    ap.add_argument("--strict-vector", action="store_true", help="Fail lint if embedded raster <image> exists")
    ap.add_argument("--strict-font-floor", action="store_true", help="Fail lint if ANY visible text renders below 6.0 pt at --width-mm")
    ap.add_argument("--browser-pages", action="store_true", help="Also emit inline-HTML pages for browser screenshot fallback")
    ap.add_argument("--lint-only", action="store_true", help="Only run static lint without exporting PDF/PNG")
    ap.add_argument("--copy-pdf-to", type=Path, help="Optional extra destination for PDF (e.g., LaTeX figs/)")
    ap.add_argument("--json-out", type=Path, help="Optional path to save lint/export JSON report")
    args = ap.parse_args()

    svg_text = args.svg.read_text(encoding="utf-8")
    lint_rep = lint_svg(
        svg_text,
        width_mm=args.width_mm,
        strict_pure_vector=args.strict_vector,
        strict_font_floor=args.strict_font_floor,
    )
    for item in lint_rep["errors"]:
        print(f"[ERR  {item['code']}] {item['message']}")
    for item in lint_rep["warnings"]:
        print(f"[WARN {item['code']}] {item['message']}")

    exp_rep: dict[str, Any] = {}
    has_xml_error = any(e["code"] == "SVG001" for e in lint_rep["errors"])
    if not args.lint_only and not has_xml_error:
        pdf_p = args.pdf or args.svg.with_suffix(".pdf")
        png_p = args.png or args.svg.with_suffix(".png")
        exp_rep = export_svg_files(
            args.svg,
            pdf_path=pdf_p,
            png_path=png_p,
            scale=args.scale,
            width_mm=args.width_mm,
            dpi=args.dpi,
        )
        if args.copy_pdf_to and pdf_p.is_file():
            args.copy_pdf_to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(pdf_p, args.copy_pdf_to)

    pages: list[str] = []
    if args.browser_pages:
        pages = write_browser_export_pages(args.svg, args.svg.parent)

    payload = {"lint": lint_rep, "export": exp_rep, "browser_pages": pages}
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        f"[DONE] {args.svg.name}: lint_ok={lint_rep['ok']} pure_vector={lint_rep['pure_vector']} "
        f"min_pt={lint_rep['min_print_font_pt']} backend={exp_rep.get('backend', 'lint-only')}"
    )
    return 0 if lint_rep["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
