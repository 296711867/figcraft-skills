#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FigCraft 2.0 · Browser Screenshot Tiling Self-Check."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def score(path: str | Path) -> tuple[float, float]:
    a = np.asarray(Image.open(path).convert("L"), dtype=np.int16)
    h, w = a.shape
    v = np.abs(a[: h // 2, :] - a[h // 2 : (h // 2) * 2, :]).mean()
    hz = np.abs(a[:, : w // 2] - a[:, w // 2 : (w // 2) * 2]).mean()
    return float(v), float(hz)


def check_file(path: str | Path, threshold: float = 6.0) -> dict:
    v, hz = score(path)
    return {
        "file": str(path),
        "vertical_diff": round(v, 2),
        "horizontal_diff": round(hz, 2),
        "suspected_tiling": bool(v < threshold and hz < threshold),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Detect browser fullPage screenshot tiling artifacts in PNG files")
    ap.add_argument("images", nargs="+", type=Path)
    ap.add_argument("--threshold", type=float, default=6.0)
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args()

    results = [check_file(p, threshold=args.threshold) for p in args.images]
    if args.as_json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for r in results:
            flag = "TILED?" if r["suspected_tiling"] else "ok"
            print(f"{r['file']:45s} vdiff={r['vertical_diff']:6.1f} hdiff={r['horizontal_diff']:6.1f} {flag}")
    return 1 if any(r["suspected_tiling"] for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
