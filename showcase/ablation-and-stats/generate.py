#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate Statistical & Ablation Suite Showcase (180 mm Pure-Vector PDF + Grayscale Print Variant)."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SCRIPTS = REPO / "skills" / "figcraft" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import audit_figure  # noqa: E402
import render  # noqa: E402


def build_spec() -> dict:
    rng = np.random.default_rng(20261226)
    g_base = rng.normal(76.2, 2.6, 55).round(3).tolist()
    g_pos = rng.normal(79.4, 2.2, 55).round(3).tolist()
    g_mha = rng.normal(82.5, 1.9, 55).round(3).tolist()
    g_full = rng.normal(85.1, 1.5, 55).round(3).tolist()

    ref_a = rng.normal(42.0, 4.8, 70)
    est_b = ref_a + rng.normal(0.35, 1.15, 70)

    x_reg = np.linspace(1.0, 10.0, 32)
    y_reg = 68.0 + 1.85 * x_reg + rng.normal(0.0, 1.35, 32)

    return {
        "type": "multi-panel",
        "title": "Ablation & Agreement Analysis (Synthetic Demo)",
        "synthetic": True,
        "provenance": {
            "source": "Deterministic synthetic showcase fixture (seed=20261226); not real experimental data",
            "note": "Demonstrates Violin, Forest CI, Bland-Altman, and Regression templates across color and grayscale palettes.",
        },
        "data": {
            "columns": 2,
            "panels": [
                {
                    "type": "violin",
                    "title": "Ablation Score Distribution",
                    "xlabel": "Model Variant",
                    "ylabel": "Score (%)",
                    "data": {
                        "groups": [
                            {"label": "Base", "values": g_base},
                            {"label": "+PE", "values": g_pos},
                            {"label": "+MHA", "values": g_mha},
                            {"label": "Full", "values": g_full},
                        ]
                    },
                },
                {
                    "type": "forest",
                    "title": "Cross-Benchmark Gain",
                    "xlabel": "Delta Score (pp)",
                    "data": {
                        "labels": ["Task A", "Task B", "Task C", "Task D", "Pooled"],
                        "effect": [2.4, 3.8, 1.9, 4.3, 3.1],
                        "lower": [0.9, 2.1, 0.3, 2.8, 2.2],
                        "upper": [3.9, 5.5, 3.5, 5.8, 4.0],
                        "interval_label": "Supplied 95% CI (synthetic demo)",
                    },
                },
                {
                    "type": "bland-altman",
                    "title": "Estimator Agreement",
                    "data": {"a": ref_a.round(3).tolist(), "b": est_b.round(3).tolist()},
                },
                {
                    "type": "regression",
                    "title": "Compute Scaling Fit",
                    "xlabel": "Compute Budget (rel.)",
                    "ylabel": "Score (%)",
                    "data": {"x": x_reg.round(3).tolist(), "y": y_reg.round(3).tolist()},
                },
            ],
        },
    }


def main() -> int:
    spec = build_spec()
    spec_out = HERE / "spec.json"
    spec_out.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    # 1. Color publication version (nature palette, 180 mm, 600 dpi)
    rep = render.render(spec, HERE / "figure", width_mm=180.0, dpi=600, palette="nature", title_mode="auto")
    preview = HERE / "preview.png"
    with Image.open(HERE / "figure.png") as im:
        orig_w, orig_h = im.size
        prev = im.copy()
        prev.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
        prev.save(preview, format="PNG", optimize=True)
        pw, ph = prev.size
    (HERE / "figure.png").unlink(missing_ok=True)
    audit_figure.strip_png_metadata(preview)

    # 2. Print-safe grayscale version (verifies R==G==B print legibility!)
    rep_g = render.render(spec, HERE / "variant_grayscale", width_mm=180.0, dpi=240, palette="grayscale", title_mode="auto")
    (HERE / "variant_grayscale.svg").unlink(missing_ok=True)
    (HERE / "variant_grayscale.pdf").unlink(missing_ok=True)
    (HERE / "variant_grayscale.json").unlink(missing_ok=True)
    (HERE / "variant_grayscale.manifest.json").unlink(missing_ok=True)
    audit_figure.strip_png_metadata(HERE / "variant_grayscale.png")

    rep["files"] = ["figure.svg", "figure.pdf", "preview.png", "variant_grayscale.png"]
    rep["export"] = {
        "png": {"file": "preview.png", "bytes": preview.stat().st_size, "width_px": pw, "height_px": ph},
        "grayscale_ok": not rep_g["text_outside_canvas"],
    }
    (HERE / "figure.manifest.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    (HERE / "figure.json").unlink(missing_ok=True)

    rec = audit_figure.init_audit(spec_out, preview, revision="r1", clean_metadata=False)
    (HERE / "audit.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    print(f"[Ablation & Stats] pure_vector={rep['pure_vector']} clipping={len(rep['text_outside_canvas'])} grayscale_clip={len(rep_g['text_outside_canvas'])}")
    return 0 if (rep["pure_vector"] and not rep["text_outside_canvas"] and not rep_g["text_outside_canvas"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
