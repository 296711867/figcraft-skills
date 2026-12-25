#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate Hero 01: SCI Bookend-12 Morandi Pure-Vector Method Architecture (180 mm PDF)."""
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
import sci_arch_kit  # noqa: E402


def main() -> int:
    spec_src = REPO / "skills" / "figcraft" / "examples" / "specs" / "sci-pipeline.json"
    spec = json.loads(spec_src.read_text(encoding="utf-8"))
    spec_out = HERE / "spec.json"
    spec_out.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    fig = sci_arch_kit.SCIFigure.from_spec(spec)
    manifest = fig.export(HERE / "figure", png_scale=2.5)

    # Rename high-res preview, strip metadata FIRST, then record exact byte size in manifest
    preview = HERE / "preview.png"
    raw_png = HERE / "figure.png"
    preview.write_bytes(raw_png.read_bytes())
    raw_png.unlink(missing_ok=True)
    audit_figure.strip_png_metadata(preview)
    with Image.open(preview) as im:
        pw, ph = im.size

    manifest["files"] = ["figure.svg", "figure.pdf", "preview.png"]
    manifest["export"]["png"] = {"file": "preview.png", "bytes": preview.stat().st_size, "width_px": pw, "height_px": ph, "scale": 2.5}
    (HERE / "figure.manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    rec = audit_figure.init_audit(spec_out, preview, revision="r1", clean_metadata=False)
    (HERE / "audit.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(
        f"[Hero 01] topo_ok={manifest['topology']['ok']} edges={manifest['topology']['edge_count']} "
        f"lint_ok={manifest['lint']['ok']} pure_vector={manifest['lint']['pure_vector']} "
        f"min_body_pt={manifest['lint']['min_body_print_font_pt']}"
    )
    return 0 if (manifest["topology"]["ok"] and manifest["lint"]["ok"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
