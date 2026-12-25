#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate Hero 04: Transformer Editorial Mechanism Explainer (180 mm Pure-Vector PDF)."""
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
import explainer_kit  # noqa: E402


def main() -> int:
    spec_src = REPO / "skills" / "figcraft" / "examples" / "specs" / "transformer-explainer.json"
    spec = json.loads(spec_src.read_text(encoding="utf-8"))
    spec_out = HERE / "spec.json"
    spec_out.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    fig = explainer_kit.ExplainerFigure.from_spec(spec)
    manifest = fig.export(HERE / "figure", png_scale=2.0)

    preview = HERE / "preview.png"
    raw_png = HERE / "figure.png"
    preview.write_bytes(raw_png.read_bytes())
    raw_png.unlink(missing_ok=True)
    audit_figure.strip_png_metadata(preview)
    with Image.open(preview) as im:
        pw, ph = im.size

    # Also render the companion live-computed Sketchnote self-attention mechanism walkthrough
    att_spec_src = REPO / "skills" / "figcraft" / "examples" / "specs" / "attention-mechanism.json"
    att_spec = json.loads(att_spec_src.read_text(encoding="utf-8"))
    att_fig = explainer_kit.ExplainerFigure.from_spec(att_spec)
    att_man = att_fig.export(HERE / "attention_sketchnote", png_scale=1.8)
    att_png = HERE / "attention_sketchnote.png"
    audit_figure.strip_png_metadata(att_png)
    # Remove intermediate manifest for companion asset to keep showcase directory focused
    (HERE / "attention_sketchnote.manifest.json").unlink(missing_ok=True)
    (HERE / "attention_sketchnote.pdf").unlink(missing_ok=True)

    manifest["files"] = ["figure.svg", "figure.pdf", "preview.png", "attention_sketchnote.svg", "attention_sketchnote.png"]
    manifest["export"]["png"] = {
        "file": "preview.png",
        "bytes": preview.stat().st_size,
        "width_px": pw,
        "height_px": ph,
        "scale": 2.0,
    }
    manifest["companion_sketchnote"] = {
        "layout": att_fig.layout,
        "theme": att_fig.theme,
        "topo_ok": att_man["topology"]["ok"],
        "lint_ok": att_man["lint"]["ok"],
        "min_print_font_pt": att_man["lint"]["min_print_font_pt"],
    }
    (HERE / "figure.manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    rec = audit_figure.init_audit(spec_out, preview, revision="r1", clean_metadata=False)
    (HERE / "audit.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    print(
        f"[Hero 04] topo_ok={manifest['topology']['ok']} nodes={manifest['topology']['node_count']} "
        f"edges={manifest['topology']['edge_count']} lint_ok={manifest['lint']['ok']} "
        f"pure_vector={manifest['lint']['pure_vector']} min_pt={manifest['lint']['min_print_font_pt']:.2f} "
        f"| sketchnote_ok={att_man['lint']['ok']} sketchnote_min_pt={att_man['lint']['min_print_font_pt']:.2f}"
    )
    ok = manifest["topology"]["ok"] and manifest["lint"]["ok"] and att_man["topology"]["ok"] and att_man["lint"]["ok"]
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
