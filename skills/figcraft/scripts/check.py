#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FigCraft 2.0 · Unified Self-Contained Behavioral & Regression Test Suite.

Runs cleanly inside a system temporary directory (never writes into skill install dir
or read-only CWD). Pass `--full` to also test all 20 chart types across all 4 palettes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

SKILL = SCRIPTS_DIR.parent

import audit_figure  # noqa: E402
import check_tiling  # noqa: E402
from core.glyphs import GLYPH_REGISTRY, render_glyph  # noqa: E402
from core.style_presets import data_palette_names, get_style, style_names  # noqa: E402
from core.typography import PrintScale  # noqa: E402
import export_and_lint  # noqa: E402
import probe_geometry  # noqa: E402
import render  # noqa: E402
import sci_arch_kit  # noqa: E402
import system_arch  # noqa: E402


def rejects(call) -> None:
    try:
        call()
    except (ValueError, KeyError):
        return
    raise AssertionError("Invalid input was unexpectedly accepted.")


def test_catalog() -> int:
    catalog = json.loads((SKILL / "assets/catalog.json").read_text(encoding="utf-8"))
    ids = [r["id"] for r in catalog]
    assert len(ids) == len(set(ids)), "Duplicate chart IDs in catalog.json"
    guided = [r for r in catalog if r["route"] == "guided-svg"]
    py_rows = [r for r in catalog if r["route"] == "python"]
    assert len(guided) == 45, f"Expected 45 guided-svg types, got {len(guided)}"
    assert {r["id"] for r in py_rows} == set(render.TYPES), "Python catalog IDs mismatch render.TYPES"
    for row in catalog:
        assert (SKILL / row["reference"]).is_file(), f"Missing reference: {row['reference']}"
        if row.get("example"):
            assert (SKILL / row["example"]).is_file(), f"Missing example: {row['example']}"
    return len(catalog)


def test_statistical_semantics(tmp: Path) -> None:
    fpr, recall, precision, _ = render.binary_curve({"y_true": [0, 1], "score": [0.5, 0.5]})
    assert np.allclose(fpr, [0, 1]) and np.allclose(recall, [0, 1])
    assert np.isclose(np.trapezoid(recall, fpr), 0.5) and np.isclose(precision[-1], 0.5)

    fpr, recall, precision, _ = render.binary_curve({"y_true": [0, 0, 1, 1], "score": [0.1, 0.2, 0.8, 0.9]})
    assert np.isclose(np.trapezoid(recall, fpr), 1.0)
    assert np.isclose(np.sum(np.diff(recall) * precision[1:]), 1.0)

    rejects(lambda: render.binary_curve({"y_true": [1, 1], "score": [0.2, 0.4]}))
    rejects(lambda: render.binary_curve({"y_true": [0, 1], "score": [0.4]}))
    rejects(lambda: render.vector({"values": [1, float("nan")]}, "values"))
    rejects(lambda: render.bounds({"y": [2], "lower": [3], "upper": [4], "interval_label": "SD"}))
    rejects(lambda: render.bounds({"y": [2], "lower": [1], "upper": [3]}))

    # Real-data provenance & immutability
    spec = {
        "type": "errorbar",
        "data": {"x": [1, 2], "y": [2, 4], "lower": [1, 3], "upper": [3, 5], "interval_label": "Supplied SD"},
        "provenance": {"source": "Behavior check fixture; not a research result"},
    }
    before = json.dumps(spec, sort_keys=True)
    rep = render.render(spec, tmp / "real", width_mm=89, dpi=120, palette="morandi")
    assert before == json.dumps(spec, sort_keys=True)
    assert not rep["synthetic"] and rep["visual_review"] == "pending"
    assert "SYNTHETIC DEMO" not in (tmp / "real.svg").read_text(encoding="utf-8")
    rejects(lambda: render.render({"type": "histogram", "data": {"values": [1, 2]}}, tmp / "no-prov"))

    # Pre-write NaN guard (no orphan files)
    bad_out = tmp / "nan-test"
    rejects(
        lambda: render.render(
            {"type": "histogram", "data": {"values": [1.0, float("nan")]}, "provenance": {"source": "test"}},
            bad_out,
        )
    )
    assert not bad_out.with_suffix(".svg").exists(), "Orphan SVG written on NaN failure"


def test_data_renders(tmp: Path, full: bool) -> None:
    palettes = data_palette_names() if full else ["morandi", "grayscale"]
    for pal in palettes:
        sub = tmp / f"plots_{pal}"
        kinds = render.TYPES if full else ("histogram", "violin", "roc", "confusion", "correlation", "multi-panel")
        for kind in kinds:
            spec = render.demo(kind)
            w_mm = 180.0 if kind == "multi-panel" else 89.0
            rep = render.render(spec, sub / kind, width_mm=w_mm, dpi=120, palette=pal)
            assert rep["synthetic"] is True and rep["visual_review"] == "pending"
            assert not rep["text_outside_canvas"], (pal, kind, rep["text_outside_canvas"])
            svg_text = (sub / f"{kind}.svg").read_text(encoding="utf-8")
            assert ET.fromstring(svg_text).tag.endswith("svg")
            assert "SYNTHETIC DEMO" in svg_text
            if kind in ("confusion", "correlation"):
                assert rep["pure_vector"] is True, f"{kind} should be pure vector!"
            assert (sub / f"{kind}.pdf").read_bytes().startswith(b"%PDF-")
            with Image.open(sub / f"{kind}.png") as im:
                assert abs(im.width - w_mm / 25.4 * 120) < 3
                if pal == "grayscale":
                    rgb = np.asarray(im.convert("RGB"))
                    assert np.array_equal(rgb[:, :, 0], rgb[:, :, 1]) and np.array_equal(rgb[:, :, 1], rgb[:, :, 2])


def test_sci_arch_and_glyphs(tmp: Path) -> None:
    # 1. Print scale math
    ps = PrintScale(width_mm=180.0, canvas_w=1160.0)
    assert 15.0 < ps.pt_to_svg(7.0) < 17.0

    # 2. All scientific glyphs produce valid SVG fragments
    for gname in GLYPH_REGISTRY:
        frag = render_glyph(gname, 10, 10, 120, 60)
        ET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">{frag}</svg>')

    # 3. Bookend-12 flagship (strict 12 nodes, 11 edges, >=6pt body print size, exact 180 mm PDF width)
    spec12 = sci_arch_kit.demo_bookend12_spec()
    fig12 = sci_arch_kit.SCIFigure.from_spec(spec12)
    m12 = fig12.export(tmp / "sci_bookend12", png_scale=1.5)
    assert m12["topology"]["ok"], m12["topology"]["issues"]
    assert m12["topology"]["node_count"] == 12 and m12["topology"]["edge_count"] == 11
    assert m12["lint"]["ok"], m12["lint"]["errors"]
    assert m12["lint"]["pure_vector"] is True
    assert m12["lint"]["min_body_print_font_pt"] >= 6.0, m12["lint"]

    # Verify actual PDF page width equals 180 mm (not unscaled 306.9 mm)
    try:
        import pymupdf

        with pymupdf.open(tmp / "sci_bookend12.pdf") as doc:
            page_w_mm = doc[0].rect.width * 25.4 / 72.0
            assert abs(page_w_mm - 180.0) < 0.8, f"Expected 180 mm PDF width, got {page_w_mm:.2f} mm"
    except ImportError:
        pass

    # Bookend-12 counterexamples: extra shortcut edge rejected; omitted bridges auto-wired and accepted
    spec_extra = json.loads(json.dumps(spec12))
    spec_extra["edges"] = [{"from": "A1", "to": "A3", "label": "shortcut"}]
    assert not sci_arch_kit.SCIFigure.from_spec(spec_extra).validate_topology()["ok"], "Extra edge should fail bookend-12"

    spec_auto = json.loads(json.dumps(spec12))
    spec_auto.pop("bridges", None)
    topo_auto = sci_arch_kit.SCIFigure.from_spec(spec_auto).validate_topology()
    assert topo_auto["ok"] and topo_auto["edge_count"] == 11, topo_auto

    # 4. Columns, two-row, layered layouts
    for lay, n_stages in (("columns", 3), ("two-row", 2), ("layered", 3)):
        spec = {
            "layout": lay,
            "width_mm": 180,
            "stages": [
                {
                    "id": f"S{i}",
                    "title": f"({chr(97+i)}) Stage {i+1}",
                    "nodes": [
                        {"id": f"N{i}a", "title": f"Node {i+1}A", "glyph": "tokens", "formula": "x_t"},
                        {"id": f"N{i}b", "title": f"Node {i+1}B", "glyph": "gaussian", "formula": "p(x)"},
                    ],
                }
                for i in range(n_stages)
            ],
            "bridges": [{"from": f"N{i}b", "to": f"N{i+1}a", "label": "h"} for i in range(n_stages - 1)],
        }
        fig = sci_arch_kit.SCIFigure.from_spec(spec)
        svg = fig.build_svg()
        topo = fig.validate_topology()
        lint = export_and_lint.lint_svg(svg)
        assert topo["ok"], (lay, topo["issues"])
        assert lint["ok"], (lay, lint["errors"])


def test_system_arch_and_skins(tmp: Path) -> None:
    spec = system_arch.demo_multi_agent_spec()
    for st in style_names():
        _ = get_style(st)
        arch = system_arch.SystemArchitecture(spec, style_name=st)
        svg, col = arch.build_svg()
        lint = export_and_lint.lint_svg(svg)
        assert col["ok"], (st, col["issues"])
        assert lint["ok"], (st, lint["errors"])


def test_linter_and_audit(tmp: Path) -> None:
    # Bad SVG must fail linter (SVG003 + SVG004 LaTeX)
    bad_svg = '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200"><text x="100" y="50" text-anchor="middle">A<tspan>x_{t}</tspan></text></svg>'
    rep = export_and_lint.lint_svg(bad_svg)
    codes = {e["code"] for e in rep["errors"]}
    assert "SVG003" in codes and "SVG004" in codes, codes

    # Audit coverage, counterexamples & tamper detection
    img_p = tmp / "dummy.png"
    Image.new("RGB", (64, 64), (240, 244, 248)).save(img_p)
    spec_p = tmp / "dummy.spec.json"
    spec_p.write_text(json.dumps(sci_arch_kit.demo_bookend12_spec()), encoding="utf-8")
    aud_p = tmp / "dummy.audit.json"
    rec = audit_figure.init_audit(spec_p, img_p)
    assert len(rec["nodes"]) == 12 and len(rec["edges"]) == 11, (len(rec["nodes"]), len(rec["edges"]))
    aud_p.write_text(json.dumps(rec), encoding="utf-8")
    code1, _ = audit_figure.validate_audit(aud_p, img_p, spec_p)
    assert code1 == 1, f"Fresh unverified audit should return 1, got {code1}"

    # Counterexample 1: empty nodes/edges claiming PASS must fail with exit code 2
    fake_empty = json.loads(json.dumps(rec))
    fake_empty["nodes"] = []
    fake_empty["edges"] = []
    fake_empty["visual_inspector"] = "qa-bot"
    fake_empty["verdict"] = "PASS"
    for q in fake_empty["topology_four_questions"].values():
        q["status"] = "pass"
        q["evidence"] = "observed clean"
    aud_p.write_text(json.dumps(fake_empty), encoding="utf-8")
    assert audit_figure.validate_audit(aud_p, img_p, spec_p)[0] == 2, "Empty audit ledger must not pass"

    # Counterexample 2: missing 1 edge must fail with exit code 2
    fake_missing = json.loads(json.dumps(rec))
    fake_missing["edges"] = fake_missing["edges"][:-1]
    aud_p.write_text(json.dumps(fake_missing), encoding="utf-8")
    assert audit_figure.validate_audit(aud_p, img_p, spec_p)[0] == 2, "Partial edge ledger must fail"

    # Counterexample 3: placeholder evidence claiming PASS must fail with exit code 2
    fake_ph = json.loads(json.dumps(rec))
    fake_ph["verdict"] = "PASS"
    fake_ph["visual_inspector"] = "unassigned"
    for q in fake_ph["topology_four_questions"].values():
        q["status"] = "pass"
    for item in fake_ph["nodes"] + fake_ph["edges"]:
        item["status"] = "pass"
    aud_p.write_text(json.dumps(fake_ph), encoding="utf-8")
    assert audit_figure.validate_audit(aud_p, img_p, spec_p)[0] == 2, "Placeholder evidence must not pass"

    # Counterexample 4: extra fabricated node must fail with exit code 2
    good_base = json.loads(json.dumps(rec))
    good_base["verdict"] = "PASS"
    good_base["visual_inspector"] = "test-suite-check"
    for q in good_base["topology_four_questions"].values():
        q["status"] = "pass"
        q["evidence"] = "verified in regression test"
    for item in good_base["nodes"] + good_base["edges"]:
        item["status"] = "pass"
        item["evidence"] = "verified in regression test"

    fake_extra = json.loads(json.dumps(good_base))
    fake_extra["nodes"].append({"id": "Z99", "status": "pass", "evidence": "fabricated"})
    aud_p.write_text(json.dumps(fake_extra), encoding="utf-8")
    assert audit_figure.validate_audit(aud_p, img_p, spec_p)[0] == 2, "Extra fabricated node must fail"

    # Counterexample 5: duplicate edge ID must fail with exit code 2
    fake_dup_edge = json.loads(json.dumps(good_base))
    fake_dup_edge["edges"][1]["id"] = fake_dup_edge["edges"][0]["id"]
    aud_p.write_text(json.dumps(fake_dup_edge), encoding="utf-8")
    assert audit_figure.validate_audit(aud_p, img_p, spec_p)[0] == 2, "Duplicate edge ID must fail"

    # Counterexample 6: specless empty ledger claiming PASS must fail with exit code 2
    fake_specless = json.loads(json.dumps(good_base))
    fake_specless["spec_file"] = ""
    fake_specless["spec_sha256"] = ""
    fake_specless["nodes"] = []
    fake_specless["edges"] = []
    aud_p.write_text(json.dumps(fake_specless), encoding="utf-8")
    assert audit_figure.validate_audit(aud_p, img_p, None)[0] == 2, "Specless zero-node ledger must not pass"

    # Genuine PASS with real evidence returns 0, then tampering image invalidates to 2
    aud_p.write_text(json.dumps(good_base), encoding="utf-8")
    assert audit_figure.validate_audit(aud_p, img_p, spec_p)[0] == 0, "Complete valid PASS should return 0"

    Image.new("RGB", (64, 64), (10, 20, 30)).save(img_p)
    code2, _ = audit_figure.validate_audit(aud_p, img_p, spec_p)
    assert code2 == 2, f"Tampered image should invalidate audit with code 2, got {code2}"

    # Pure-numpy probe_geometry basic fallback
    canvas = np.full((120, 160, 3), 255, dtype=int)
    canvas[20:70, 30:110] = (180, 200, 220)
    boxes = probe_geometry.find_fill_boxes_basic(canvas, (180, 200, 220), tol=20, min_area=500)
    assert len(boxes) == 1, boxes

    # Tiling check runs cleanly
    tile_res = check_tiling.check_file(img_p)
    assert "vertical_diff" in tile_res


def main() -> int:
    ap = argparse.ArgumentParser(description="FigCraft 2.0 Comprehensive Verification Suite")
    ap.add_argument("--full", action="store_true", help="Run all 20 chart types across all 4 palettes")
    args = ap.parse_args()

    n_cat = test_catalog()
    with tempfile.TemporaryDirectory(prefix="figcraft-check-") as td:
        tmp = Path(td)
        test_statistical_semantics(tmp)
        test_data_renders(tmp, full=args.full)
        test_sci_arch_and_glyphs(tmp)
        test_system_arch_and_skins(tmp)
        test_linter_and_audit(tmp)

    mode = "FULL (20x4 palettes)" if args.full else "STANDARD"
    print(
        f"PASS [{mode}]: {n_cat} catalog types; statistical semantics; "
        f"pure-vector matrices; 4 SCI layouts + {len(GLYPH_REGISTRY)} glyphs; "
        f"5 system skins; SVG linter; RenderAudit v2 tamper check; probe_geometry fallback."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
