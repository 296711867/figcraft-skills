#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FigCraft 2.0 · Environment & Font Diagnostic CLI."""
from __future__ import annotations

import importlib
from pathlib import Path
import platform
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from core.typography import (  # noqa: E402
    CJK_SANS_CANDIDATES,
    SCI_MATH_CANDIDATES,
    SCI_SERIF_CANDIDATES,
    installed_matplotlib_fonts,
)


def main() -> int:
    print(f"FigCraft Doctor · Python {platform.python_version()} ({platform.system()})")
    print("-" * 60)

    deps = [
        ("numpy", "Scientific plots & geometry probe", True),
        ("matplotlib", "20 scientific plot templates", True),
        ("PIL", "Image inspection, tiling check & gallery", True),
        ("cairosvg", "One-command pure-vector SVG -> PDF/PNG", False),
        ("scipy", "Fast connected components in probe_geometry (optional)", False),
        ("pymupdf", "PDF inspection & vector-preserving deck PDF merge (optional)", False),
        ("pptx", "16:9 PPTX deck assembly via merge_deck.py (optional)", False),
    ]
    missing_core = 0
    for mod, desc, required in deps:
        try:
            m = importlib.import_module(mod)
            ver = getattr(m, "__version__", "installed")
            print(f"  [OK]   {mod:12s} {str(ver):12s}  {desc}")
        except Exception:
            tag = "MISS!" if required else "OPT  "
            if required:
                missing_core += 1
            print(f"  [{tag}] {mod:12s} {'-':12s}  {desc}")

    print("-" * 60)
    avail = installed_matplotlib_fonts()
    if avail:
        for label, pool in (
            ("SCI Serif", SCI_SERIF_CANDIDATES),
            ("SCI Math ", SCI_MATH_CANDIDATES),
            ("CJK Sans ", CJK_SANS_CANDIDATES),
        ):
            hits = [f for f in pool if f in avail]
            status = ", ".join(hits[:3]) if hits else "NONE FOUND (fallback only)"
            print(f"  Font {label}: {status}")
    else:
        print("  Font check skipped (matplotlib unavailable).")

    print("-" * 60)
    print("Core status:", "READY" if missing_core == 0 else f"MISSING {missing_core} core dependency(ies)")
    return 0 if missing_core == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
