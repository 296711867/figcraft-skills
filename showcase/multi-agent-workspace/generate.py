#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate Hero 03: Multi-Agent Research Workspace (One Source -> Pastel / Academic / Tech)."""
from __future__ import annotations

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SCRIPTS = REPO / "skills" / "figcraft" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import audit_figure  # noqa: E402
import export_and_lint  # noqa: E402
import system_arch  # noqa: E402


def main() -> int:
    spec_src = REPO / "skills" / "figcraft" / "examples" / "specs" / "multi-agent.json"
    spec = json.loads(spec_src.read_text(encoding="utf-8"))
    spec_out = HERE / "spec.json"
    spec_out.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    # Render pastel (flagship preview) + academic & tech variants from the exact same spec!
    all_ok = True
    for st in ("pastel", "academic", "tech"):
        arch = system_arch.SystemArchitecture(spec, style_name=st)
        svg_text, col = arch.build_svg()
        lint = export_and_lint.lint_svg(svg_text, width_mm=180.0)
        stem = HERE / ("figure" if st == "pastel" else f"variant_{st}")
        svg_p = stem.with_suffix(".svg")
        svg_p.write_text(svg_text, encoding="utf-8")
        png_p = (HERE / "preview.png") if st == "pastel" else stem.with_suffix(".png")
        pdf_p = (HERE / "figure.pdf") if st == "pastel" else None
        export_and_lint.export_svg_files(
            svg_p,
            pdf_path=pdf_p,
            png_path=png_p,
            scale=1.8 if st == "pastel" else 1.4,
            width_mm=180.0 if pdf_p else None,
        )
        print(f"[Hero 03:{st:8s}] collisions={len(col['issues'])} lint_ok={lint['ok']} -> {png_p.name}")
        if not col["ok"] or not lint["ok"]:
            all_ok = False

    rec = audit_figure.init_audit(spec_out, HERE / "preview.png", revision="r0", clean_metadata=True)
    (HERE / "audit.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
