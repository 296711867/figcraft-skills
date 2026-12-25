#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate Hero 02: 4-Panel Publication Model Evaluation (180 mm, 600 dpi, Pure Vector).

All four panels (ROC, Precision-Recall, Calibration, Confusion Matrix) are computed from
the exact same deterministic synthetic benchmark table saved in `data/predictions.json`.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SCRIPTS = REPO / "skills" / "figcraft" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import audit_figure  # noqa: E402
import render  # noqa: E402


def build_benchmark_data() -> dict:
    rng = np.random.default_rng(20261225)
    n = 400
    y_true = np.array([0] * 260 + [1] * 140, dtype=int)
    rng.shuffle(y_true)

    def _prob(sep: float, bias: float, noise: float) -> list[float]:
        logits = sep * (2 * y_true - 1) + bias + rng.normal(0.0, noise, n)
        p = 1.0 / (1.0 + np.exp(-logits))
        return [round(float(v), 5) for v in np.clip(p, 0.002, 0.998)]

    p_ours = _prob(1.65, -0.15, 0.85)
    p_base_a = _prob(1.15, 0.25, 0.95)
    p_base_b = _prob(0.80, -0.35, 1.05)

    # Confusion matrix for Proposed model at threshold 0.50 (exact counts from same y_true & p_ours)
    pred_ours = (np.asarray(p_ours) >= 0.50).astype(int)
    tn = int(np.sum((y_true == 0) & (pred_ours == 0)))
    fp = int(np.sum((y_true == 0) & (pred_ours == 1)))
    fn = int(np.sum((y_true == 1) & (pred_ours == 0)))
    tp = int(np.sum((y_true == 1) & (pred_ours == 1)))

    return {
        "y_true": y_true.tolist(),
        "models": {
            "Proposed": p_ours,
            "Baseline A": p_base_a,
            "Baseline B": p_base_b,
        },
        "threshold": 0.50,
        "proposed_confusion": [[tn, fp], [fn, tp]],
        "note": "Explicit deterministic synthetic benchmark (seed=20261225, N=400, 35% positive prevalence) for FigCraft showcase.",
    }


def main() -> int:
    data_dir = HERE / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    bench = build_benchmark_data()
    (data_dir / "predictions.json").write_text(json.dumps(bench, indent=2) + "\n", encoding="utf-8")

    y_true = bench["y_true"]
    roc_series = [{"label": name, "y_true": y_true, "score": scores} for name, scores in bench["models"].items()]
    cal_series = [{"label": name, "y_true": y_true, "probability": scores} for name, scores in bench["models"].items()]

    spec = {
        "type": "multi-panel",
        "title": "Model Evaluation (Synthetic Benchmark)",
        "synthetic": True,
        "provenance": {
            "source": "showcase/model-evaluation/data/predictions.json (synthetic benchmark, seed=20261225, N=400)",
            "note": "All four panels derive from the same frozen predictions table; synthetic showcase only.",
        },
        "data": {
            "columns": 2,
            "panels": [
                {"type": "roc", "title": "ROC Comparison", "data": {"series": roc_series}},
                {"type": "precision-recall", "title": "Precision-Recall", "data": {"series": roc_series}},
                {"type": "calibration", "title": "Probability Calibration", "data": {"series": cal_series, "bins": 8}},
                {
                    "type": "confusion",
                    "title": "Confusion Matrix (Proposed, τ=0.5)",
                    "data": {"labels": ["Negative", "Positive"], "matrix": bench["proposed_confusion"], "normalize": False},
                },
            ],
        },
    }
    spec_out = HERE / "spec.json"
    spec_out.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    rep = render.render(
        spec,
        HERE / "figure",
        width_mm=180.0,
        dpi=600,
        palette="morandi",
        title_mode="auto",
        vector_heatmap=True,
    )
    # Create clean preview copy at ~1800px width for fast GitHub display while keeping full 180 mm vector PDF & SVG
    from PIL import Image

    preview = HERE / "preview.png"
    with Image.open(HERE / "figure.png") as im:
        orig_w, orig_h = im.size
        prev = im.copy()
        prev.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
        prev.save(preview, format="PNG", optimize=True)
        pw, ph = prev.size
    (HERE / "figure.png").unlink(missing_ok=True)

    # Sync manifest to exact files retained in repository (zero stale figure.png reference)
    rep["files"] = ["figure.svg", "figure.pdf", "preview.png"]
    rep["export_png_dpi"] = 600
    rep["export_png_pixels"] = [orig_w, orig_h]
    rep["preview_png"] = {"file": "preview.png", "width_px": pw, "height_px": ph, "note": "Downscaled web preview; regenerate 600 dpi PNG via generate.py"}
    (HERE / "figure.manifest.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    rec = audit_figure.init_audit(spec_out, preview, revision="r1", clean_metadata=True)
    (HERE / "audit.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(
        f"[Hero 02] pure_vector={rep['pure_vector']} clipping={len(rep['text_outside_canvas'])} "
        f"palette={rep['palette']} matrix={bench['proposed_confusion']}"
    )
    return 0 if (rep["pure_vector"] and not rep["text_outside_canvas"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
