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
from core.glyphs import EXPLAINER_GLYPHS, GLYPH_REGISTRY, render_glyph  # noqa: E402
from core.style_presets import data_palette_names, get_explainer_palette, get_style, style_names  # noqa: E402
from core.typography import PrintScale  # noqa: E402
import explainer_kit  # noqa: E402
import export_and_lint  # noqa: E402
import merge_deck  # noqa: E402
import probe_geometry  # noqa: E402
import render  # noqa: E402
import sci_arch_kit  # noqa: E402
import system_arch  # noqa: E402


def rejects(call) -> None:
    try:
        call()
    except (ValueError, KeyError, FileNotFoundError):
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

    # 2. All 36 scientific & mechanism glyphs produce valid SVG fragments
    assert len(GLYPH_REGISTRY) == 36, f"Expected 36 glyphs, got {len(GLYPH_REGISTRY)}"
    assert EXPLAINER_GLYPHS <= set(GLYPH_REGISTRY), "Missing explainer glyphs in GLYPH_REGISTRY"
    assert len(style_names()) == 5 and "explainer" not in style_names(), style_names()
    for gname in GLYPH_REGISTRY:
        frag = render_glyph(gname, 10, 10, 120, 60)
        ET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">{frag}</svg>')

    # 3. Bookend-12 flagship (strict 12 nodes, 11 edges, >=6pt body print size, exact 180 mm PDF width)
    spec12 = sci_arch_kit.demo_bookend12_spec()
    fig12 = sci_arch_kit.SCIFigure.from_spec(spec12)
    svg12 = fig12.build_svg()
    assert 'id="hero-title"' not in svg12 and 'id="comparison-strip"' not in svg12, "Morandi SCI figure must stay free of explainer banners"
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


def test_explainer_and_deck(tmp: Path) -> None:
    # 1. Explainer semantic palettes
    for theme in ("editorial", "sketchnote"):
        pal = get_explainer_palette(theme)
        assert "encoder" in pal and "cross" in pal and "norm" in pal

    # 2. Live Scaled Dot-Product Attention math verification (both unmasked and causal)
    att_spec = explainer_kit.demo_attention_mechanism_spec("sketchnote")
    calc = explainer_kit.compute_scaled_dot_product_attention(att_spec["Q"], att_spec["K"], att_spec["V"], causal_mask=False)
    w_arr = np.asarray(calc["weights"], dtype=float)
    assert np.allclose(w_arr.sum(axis=1), 1.0)
    calc_c = explainer_kit.compute_scaled_dot_product_attention(att_spec["Q"], att_spec["K"], att_spec["V"], causal_mask=True)
    wc_arr = np.asarray(calc_c["weights"], dtype=float)
    assert np.allclose(wc_arr.sum(axis=1), 1.0)
    assert np.allclose(np.triu(wc_arr, k=1), 0.0)

    # 3. Hero 04 Transformer Explainer (encoder-decoder) + Mechanism Flow (sketchnote & editorial)
    tf_spec = explainer_kit.demo_transformer_spec()
    tf_fig = explainer_kit.ExplainerFigure.from_spec(tf_spec)
    tf_man = tf_fig.export(tmp / "transformer_explainer", png_scale=1.5)
    assert tf_man["topology"]["ok"], tf_man["topology"]["issues"]
    assert tf_man["topology"]["node_count"] == 20 and tf_man["topology"]["edge_count"] == 25
    assert tf_man["lint"]["ok"], tf_man["lint"]["errors"]
    assert tf_man["lint"]["pure_vector"] is True
    assert tf_man["lint"]["min_print_font_pt"] >= 6.0, tf_man["lint"]
    tf_svg = (tmp / "transformer_explainer.svg").read_text(encoding="utf-8")
    assert "Replace Recurrence with Attention" in tf_svg and "Recurence" not in tf_svg

    try:
        import pymupdf

        with pymupdf.open(tmp / "transformer_explainer.pdf") as doc:
            pg = doc[0]
            page_w_mm = pg.rect.width * 25.4 / 72.0
            assert abs(page_w_mm - 180.0) < 0.8, f"Expected 180 mm PDF width, got {page_w_mm:.2f} mm"
            assert len(pg.get_images(full=True)) == 0, "Transformer PDF should contain zero embedded raster images"
            assert "Recurrence" in pg.get_text("text")
    except ImportError:
        pass

    for theme in ("editorial", "sketchnote"):
        mspec = explainer_kit.demo_attention_mechanism_spec(theme)
        mfig = explainer_kit.ExplainerFigure.from_spec(mspec)
        mman = mfig.export(tmp / f"attn_{theme}", png_scale=1.2)
        assert mman["topology"]["ok"] and mman["lint"]["ok"], (theme, mman["topology"], mman["lint"])
        assert mman["lint"]["min_print_font_pt"] >= 6.0, (theme, mman["lint"])

    # 4. Scientific counterexamples (must all be rejected!)
    bad_swap = json.loads(json.dumps(tf_spec))
    bad_swap["cross_wiring"]["Q_from"] = "encoder_memory"
    rejects(lambda: explainer_kit.ExplainerFigure.from_spec(bad_swap).build_svg())

    # P0-3 counterexample: invalid feedback loop Q_from=dec_ffn_norm must be rejected
    bad_loop = json.loads(json.dumps(tf_spec))
    bad_loop["cross_wiring"]["Q_from"] = "dec_ffn_norm"
    rejects(lambda: explainer_kit.ExplainerFigure.from_spec(bad_loop).build_svg())

    # P1-1 counterexample: target_prefix length mismatch vs masked/cross attention must fail
    bad_dim = json.loads(json.dumps(tf_spec))
    bad_dim["example"]["target_prefix"] = ["<bos>", "le"]  # length 2 vs 4x4 / 4x6 matrices
    rejects(lambda: explainer_kit.ExplainerFigure.from_spec(bad_dim).build_svg())

    bad_leak = json.loads(json.dumps(tf_spec))
    bad_leak["masked_self_attention_weights"][0] = [0.8, 0.2, 0.0, 0.0]
    rejects(lambda: explainer_kit.ExplainerFigure.from_spec(bad_leak).build_svg())

    bad_prob = json.loads(json.dumps(tf_spec))
    bad_prob["output_distribution"]["probabilities"] = [0.62, 0.14, 0.08, 0.05, 0.02, -0.05]
    rejects(lambda: explainer_kit.ExplainerFigure.from_spec(bad_prob).build_svg())

    bad_typo = json.loads(json.dumps(tf_spec))
    bad_typo["comparison"]["heading"] = "Key Contribution: Replace Recurence with Attention"
    rejects(lambda: explainer_kit.ExplainerFigure.from_spec(bad_typo).build_svg())

    # P1-4 dynamic next-token caption check
    custom_tgt = json.loads(json.dumps(tf_spec))
    custom_tgt["example"]["target_prefix"] = ["<bos>", "je", "vois", "un"]
    custom_svg = explainer_kit.ExplainerFigure.from_spec(custom_tgt).build_svg()
    assert "(next token after un)" in custom_svg and "(next token after le)" not in custom_svg

    # P1-2 data-driven Z check: zeroing V must change generated SVG
    att_z1 = explainer_kit.demo_attention_mechanism_spec("sketchnote")
    att_z0 = json.loads(json.dumps(att_z1))
    att_z0["V"] = [[0.0, 0.0, 0.0] for _ in att_z0["V"]]
    svg_z1 = explainer_kit.ExplainerFigure.from_spec(att_z1).build_svg()
    svg_z0 = explainer_kit.ExplainerFigure.from_spec(att_z0).build_svg()
    assert svg_z1 != svg_z0 and "0.00" in svg_z0

    # P1-3 dynamic 5-token layout must keep strictly forward arrows, and 7 tokens must be rejected
    att_5 = json.loads(json.dumps(att_z1))
    att_5["tokens"] = ["I", "love", "very", "deep", "AI"]
    att_5["Q"].append([0.5, 0.5, 0.5, 0.5])
    att_5["K"].append([0.5, 0.5, 0.5, 0.5])
    att_5["V"].append([0.4, 0.5, 0.6])
    fig_5 = explainer_kit.ExplainerFigure.from_spec(att_5)
    svg_5 = fig_5.build_svg()
    lint_5 = export_and_lint.lint_svg(svg_5, width_mm=180.0, strict_pure_vector=True, strict_font_floor=True)
    assert lint_5["ok"] and lint_5["min_print_font_pt"] >= 6.0, lint_5
    root_5 = ET.fromstring(svg_5)
    for ln in root_5.iter():
        if ln.tag.endswith("line") and ln.attrib.get("marker-end") == "url(#arr-enc)":
            assert float(ln.attrib["x2"]) > float(ln.attrib["x1"]) + 10.0, f"Inverted/zero-length arrow: {ln.attrib}"

    att_7 = json.loads(json.dumps(att_z1))
    att_7["tokens"] = [f"t{i}" for i in range(7)]
    att_7["Q"] = [[1.0, 0.0]] * 7
    att_7["K"] = [[1.0, 0.0]] * 7
    att_7["V"] = [[1.0, 0.0]] * 7
    rejects(lambda: explainer_kit.ExplainerFigure.from_spec(att_7).build_svg())

    # P1-7 strict font-floor counterexamples (<6 pt direct AND via <g transform="scale(0.5)">)
    tiny_svg = '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="800" viewBox="0 0 1440 800"><text x="100" y="100" font-size="12.0">tiny</text></svg>'
    tiny_lint = export_and_lint.lint_svg(tiny_svg, width_mm=180.0, strict_font_floor=True)
    assert not tiny_lint["ok"] and any(e["code"] == "SVG011" for e in tiny_lint["errors"]), tiny_lint

    scaled_svg = '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="800" viewBox="0 0 1440 800"><g transform="scale(0.5)"><text x="100" y="100" font-size="18.0">scaled</text></g></svg>'
    scaled_lint = export_and_lint.lint_svg(scaled_svg, width_mm=180.0, strict_font_floor=True)
    assert not scaled_lint["ok"] and scaled_lint["min_print_font_pt"] < 4.0, scaled_lint

    # 5. Port-aware RenderAudit v2 tests for explainer
    tf_spec_p = tmp / "tf.spec.json"
    tf_spec_p.write_text(json.dumps(tf_spec), encoding="utf-8", newline="\n")
    tf_png_p = tmp / "transformer_explainer.png"
    tf_aud_p = tmp / "tf.audit.json"
    rec = audit_figure.init_audit(tf_spec_p, tf_png_p)
    assert rec["figure_kind"] == "explainer"
    assert len(rec["nodes"]) == 20 and len(rec["edges"]) == 25, (len(rec["nodes"]), len(rec["edges"]))
    good_tf = json.loads(json.dumps(rec))
    good_tf["verdict"] = "PASS"
    good_tf["visual_inspector"] = "test-suite-check"
    for q in good_tf["topology_four_questions"].values():
        q["status"] = "pass"
        q["evidence"] = "verified in regression test"
    for item in good_tf["nodes"] + good_tf["edges"]:
        item["status"] = "pass"
        item["evidence"] = "verified in regression test"
    tf_aud_p.write_text(json.dumps(good_tf), encoding="utf-8", newline="\n")
    assert audit_figure.validate_audit(tf_aud_p, tf_png_p, tf_spec_p)[0] == 0

    # P0-1 counterexamples: stripping spec_sha256 + omitting --spec + dropping edges MUST fail with code 2
    # EVEN if figure_kind is deleted or spoofed to "data"!
    for spoof_mode in ("keep", "delete_kind", "spoof_data"):
        bypass_tf = json.loads(json.dumps(good_tf))
        bypass_tf["spec_file"] = ""
        bypass_tf["spec_sha256"] = ""
        bypass_tf["edges"] = []
        if spoof_mode == "delete_kind":
            bypass_tf.pop("figure_kind", None)
        elif spoof_mode == "spoof_data":
            bypass_tf["figure_kind"] = "data"
        tf_aud_p.write_text(json.dumps(bypass_tf), encoding="utf-8", newline="\n")
        assert audit_figure.validate_audit(tf_aud_p, tf_png_p, None)[0] == 2, f"Specless PASS bypass ({spoof_mode}) must fail!"

    # Spoofing figure_kind even with bound spec must fail with code 2
    spoof_kind = json.loads(json.dumps(good_tf))
    spoof_kind["figure_kind"] = "data"
    tf_aud_p.write_text(json.dumps(spoof_kind), encoding="utf-8", newline="\n")
    assert audit_figure.validate_audit(tf_aud_p, tf_png_p, tf_spec_p)[0] == 2, "Spoofed figure_kind with bound spec must fail!"

    # Deleting 1 residual edge must fail port-aware audit
    drop_res = json.loads(json.dumps(good_tf))
    drop_res["edges"] = [e for e in drop_res["edges"] if e["id"] != "e06_enc_sa_res"]
    tf_aud_p.write_text(json.dumps(drop_res), encoding="utf-8", newline="\n")
    assert audit_figure.validate_audit(tf_aud_p, tf_png_p, tf_spec_p)[0] == 2

    # Swapping K port -> V port must fail port-aware audit
    swap_port = json.loads(json.dumps(good_tf))
    for e in swap_port["edges"]:
        if e["id"] == "e17_cross_k":
            e["to_port"] = "V"
    tf_aud_p.write_text(json.dumps(swap_port), encoding="utf-8", newline="\n")
    assert audit_figure.validate_audit(tf_aud_p, tf_png_p, tf_spec_p)[0] == 2

    # 6. Deck merger tests (natural order, ignore drafts, RGBA+RGB-tRNS->white, aspect fit, 960x540 pt PDF, true vector PDF)
    import importlib.util

    has_pptx = importlib.util.find_spec("pptx") is not None
    deck_dir = tmp / "deck_sample"
    img_dir = deck_dir / "images"
    img_dir.mkdir(parents=True)
    Image.new("RGB", (640, 360), (235, 242, 250)).save(img_dir / "1-cover.png")
    rgba = Image.new("RGBA", (400, 300), (0, 0, 0, 0))
    for px in range(100, 300):
        for py in range(80, 220):
            rgba.putpixel((px, py), (49, 94, 155, 255))
    rgba.save(img_dir / "2-rgba-4x3.png")
    # RGB PNG with tRNS transparency key (black color key -> must composite to white, NOT black!)
    rgb_trns = Image.new("RGB", (120, 90), (0, 0, 0))
    rgb_trns.save(img_dir / "3-rgb-trns.png", transparency=(0, 0, 0))
    Image.new("RGB", (300, 500), (245, 240, 250)).save(img_dir / "10-portrait.png")
    Image.new("RGB", (200, 200), (255, 0, 0)).save(img_dir / "draft_backup.png")  # MUST be ignored!
    # Slide 1 paired with pure-vector PDF; Slide 10 paired with raster-backed PDF -> vector_pages must be 1, not 2!
    if (tmp / "transformer_explainer.pdf").is_file():
        (img_dir / "1-cover.pdf").write_bytes((tmp / "transformer_explainer.pdf").read_bytes())
    Image.new("RGB", (300, 500), (245, 240, 250)).save(img_dir / "10-portrait.pdf", resolution=144.0)

    fmts = ("pptx", "pdf") if has_pptx else ("pdf",)
    drep = merge_deck.merge_deck(deck_dir=deck_dir, out_base=deck_dir / "out", fit="contain", formats=fmts, expect_count=4)
    assert drep["slide_count"] == 4
    assert [s["title"] for s in drep["slides"]] == ["1-cover", "2-rgba-4x3", "3-rgb-trns", "10-portrait"], drep["slides"]
    if has_pptx:
        assert drep["outputs"]["pptx"]["delivery_mode"] == "image-based"
    assert drep["outputs"]["pdf"]["pages"] == 4
    assert drep["outputs"]["pdf"]["page_size_pt"] == [960.0, 540.0]

    rejects(lambda: merge_deck.merge_deck(deck_dir=deck_dir, out_base=deck_dir / "bad_strict", fit="strict-16x9", formats=("pdf",)))
    rejects(lambda: merge_deck.merge_deck(deck_dir=deck_dir, out_base=deck_dir / "bad_cnt", expect_count=6, formats=("pdf",)))
    rejects(lambda: merge_deck.resolve_slide_sources(deck_dir=tmp / "empty_dir_missing"))

    # Verify both RGBA and RGB+tRNS transparent pixels composite onto WHITE
    assert merge_deck._load_clean_rgb(img_dir / "2-rgba-4x3.png").getpixel((5, 5)) == (255, 255, 255)
    assert merge_deck._load_clean_rgb(img_dir / "3-rgb-trns.png").getpixel((5, 5)) == (255, 255, 255)
    try:
        import pymupdf

        assert drep["outputs"]["pdf"]["pdf_pages_embedded"] == 2
        assert drep["outputs"]["pdf"]["vector_pages"] == 1, f"Raster PDF miscounted as vector: {drep['outputs']['pdf']}"
        with pymupdf.open(deck_dir / "out.pdf") as ddoc:
            assert len(ddoc) == 4
            for pg in ddoc:
                assert abs(pg.rect.width - 960.0) < 0.5 and abs(pg.rect.height - 540.0) < 0.5
            assert len(ddoc[0].get_images(full=True)) == 0
            assert "Recurrence" in ddoc[0].get_text("text")
    except ImportError:
        pass


def main() -> int:
    ap = argparse.ArgumentParser(description="FigCraft 2.1 Comprehensive Verification Suite")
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
        test_explainer_and_deck(tmp)

    mode = "FULL (20x4 palettes)" if args.full else "STANDARD"
    print(
        f"PASS [{mode}]: {n_cat} catalog types; statistical semantics; "
        f"pure-vector matrices; 4 SCI layouts + {len(GLYPH_REGISTRY)} glyphs; "
        f"explainer (encoder-decoder + mechanism-flow) + port-aware RenderAudit v2; "
        f"16:9 vector-aware merge_deck; 5 system skins; SVG linter; probe_geometry fallback."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
