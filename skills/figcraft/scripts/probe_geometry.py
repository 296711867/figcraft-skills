#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FigCraft 2.0 · Bitmap Geometry & Palette Prober (Route D: Reference Replication).

Extracts exact bounding boxes, dominant fill/stroke palette, text-row baselines,
and dark connector runs from a reference bitmap without eyeballing coordinates.
Works with numpy + Pillow alone (scipy optional; pure-numpy BFS fallback built in).
"""
from __future__ import annotations

import argparse
from collections import deque
import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw


def load(path: str | Path) -> np.ndarray:
    """Return RGB int array of shape H x W x 3."""
    return np.array(Image.open(path).convert("RGB")).astype(int)


def px(a: np.ndarray, x: int, y: int, label: str = "") -> tuple[int, int, int]:
    val = tuple(int(v) for v in a[y, x])
    print(f"{label or ''}({x},{y}) = {val}")
    return val


def color_mask(a: np.ndarray, color: tuple[int, int, int], tol: int = 30) -> np.ndarray:
    return np.abs(a - np.array(color)).sum(axis=2) < tol


def clusters(idx: np.ndarray, gap: int = 8) -> list[tuple[int, int]]:
    idx = np.unique(idx)
    if len(idx) == 0:
        return []
    out, s, p = [], int(idx[0]), int(idx[0])
    for v in idx[1:]:
        vi = int(v)
        if vi - p > gap:
            out.append((s, p))
            s = vi
        p = vi
    out.append((s, p))
    return out


def find_fill_boxes_basic(
    a: np.ndarray,
    color: tuple[int, int, int],
    tol: int = 30,
    min_area: int = 800,
    stride: int = 2,
) -> list[tuple[int, int, int, int, int]]:
    """Pure-numpy/Python connected-component box finder (no scipy required)."""
    mask = color_mask(a, color, tol)[::stride, ::stride]
    h, w = mask.shape
    visited = np.zeros((h, w), dtype=bool)
    boxes: list[tuple[int, int, int, int, int]] = []
    min_cells = max(4, min_area // (stride * stride))

    for r in range(h):
        for c in range(w):
            if not mask[r, c] or visited[r, c]:
                continue
            q = deque([(r, c)])
            visited[r, c] = True
            r0 = r1 = r
            c0 = c1 = c
            cnt = 0
            while q:
                cr, cc = q.popleft()
                cnt += 1
                if cr < r0:
                    r0 = cr
                if cr > r1:
                    r1 = cr
                if cc < c0:
                    c0 = cc
                if cc > c1:
                    c1 = cc
                for nr, nc in ((cr - 1, cc), (cr + 1, cc), (cr, cc - 1), (cr, cc + 1)):
                    if 0 <= nr < h and 0 <= nc < w and mask[nr, nc] and not visited[nr, nc]:
                        visited[nr, nc] = True
                        q.append((nr, nc))
            if cnt >= min_cells:
                boxes.append((c0 * stride, r0 * stride, c1 * stride, r1 * stride, cnt * stride * stride))
    return sorted(boxes, key=lambda b: (b[1], b[0]))


def find_fill_boxes(
    a: np.ndarray,
    color: tuple[int, int, int],
    tol: int = 30,
    min_area: int = 800,
) -> list[tuple[int, int, int, int, int]]:
    """Find filled boxes by color connected components (uses scipy if available, else basic BFS)."""
    try:
        from scipy import ndimage
    except ImportError:
        return find_fill_boxes_basic(a, color, tol=tol, min_area=min_area)
    lab, n = ndimage.label(color_mask(a, color, tol))
    out = []
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if len(xs) >= min_area:
            out.append((int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()), int(len(xs))))
    return sorted(out, key=lambda b: (b[1], b[0]))


def darkruns_row(a: np.ndarray, y: int, x0: int, x1: int, thr: int = 380) -> list[tuple[int, int]]:
    return clusters(np.where(a[y, x0:x1].sum(axis=1) < thr)[0] + x0, gap=3)


def darkruns_col(a: np.ndarray, x: int, y0: int, y1: int, thr: int = 380) -> list[tuple[int, int]]:
    return clusters(np.where(a[y0:y1, x].sum(axis=1) < thr)[0] + y0, gap=3)


def text_rows(a: np.ndarray, x0: int, y0: int, x1: int, y1: int, thr: int = 430) -> list[tuple[int, int]]:
    sub = a[y0:y1, x0:x1].sum(axis=2)
    rows = np.where((sub < thr).sum(axis=1) > 2)[0]
    return clusters(rows + y0, gap=5)


def ring_scan(a: np.ndarray, col: int, y0: int, y1: int, thr: int = 260) -> list[tuple[int, int]]:
    return darkruns_col(a, col, y0, y1, thr)


def darkest(a: np.ndarray, x0: int, y0: int, x1: int, y1: int) -> tuple[int, int, int]:
    r = a[y0:y1, x0:x1].reshape(-1, 3)
    return tuple(int(v) for v in r[r.sum(axis=1).argmin()])


def mean_color(a: np.ndarray, x0: int, y0: int, x1: int, y1: int) -> tuple[int, int, int]:
    r = a[y0:y1, x0:x1].reshape(-1, 3)
    return tuple(int(v) for v in r.mean(axis=0).round().astype(int))


def hexc(rgb: tuple[int, int, int]) -> str:
    return "#%02X%02X%02X" % rgb


def extract_dominant_palette(a: np.ndarray, top_k: int = 8) -> list[dict[str, Any]]:
    """Quantize image into 16-step RGB bins and return dominant non-white colors."""
    q = (a[::2, ::2] // 16) * 16 + 8
    flat = q.reshape(-1, 3)
    uniq, counts = np.unique(flat, axis=0, return_counts=True)
    order = np.argsort(-counts)
    total = float(flat.shape[0])
    out: list[dict[str, Any]] = []
    for idx in order:
        rgb = tuple(int(v) for v in uniq[idx])
        if min(rgb) > 242:  # skip near-white background
            continue
        frac = float(counts[idx]) / total
        if frac < 0.002:
            break
        out.append({"rgb": list(rgb), "hex": hexc(rgb), "fraction": round(frac, 4)})
        if len(out) >= top_k:
            break
    return out


def probe_image_to_dir(image_path: Path, out_dir: Path) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    a = load(image_path)
    h, w = int(a.shape[0]), int(a.shape[1])
    palette = extract_dominant_palette(a, top_k=8)
    regions: list[dict[str, Any]] = []
    for entry in palette[:5]:
        boxes = find_fill_boxes(a, tuple(entry["rgb"]), tol=36, min_area=max(600, (w * h) // 400))
        for b in boxes:
            regions.append({"color": entry["hex"], "x0": b[0], "y0": b[1], "x1": b[2], "y1": b[3], "area": b[4]})

    geometry = {"image": str(image_path.name), "width": w, "height": h, "region_count": len(regions)}
    (out_dir / "geometry.json").write_text(json.dumps(geometry, indent=2) + "\n", encoding="utf-8")
    (out_dir / "palette.json").write_text(json.dumps(palette, indent=2) + "\n", encoding="utf-8")
    (out_dir / "regions.json").write_text(json.dumps(regions, indent=2) + "\n", encoding="utf-8")

    # Save visual overlay for agent verification
    ov = Image.open(image_path).convert("RGB")
    draw = ImageDraw.Draw(ov)
    for idx, reg in enumerate(regions):
        draw.rectangle([reg["x0"], reg["y0"], reg["x1"], reg["y1"]], outline="#E11D48", width=2)
        draw.text((reg["x0"] + 4, reg["y0"] + 2), f"R{idx+1}", fill="#E11D48")
    ov.save(out_dir / "overlay.png")
    return geometry


def main() -> int:
    ap = argparse.ArgumentParser(description="Probe reference bitmap geometry, dominant palette, and candidate boxes")
    ap.add_argument("--image", required=True, type=Path, help="Reference PNG/JPG path")
    ap.add_argument("--out", type=Path, default=Path("figure-output/probe"), help="Output directory")
    args = ap.parse_args()
    geo = probe_image_to_dir(args.image, args.out)
    print(f"[PROBE] {geo['image']} ({geo['width']}x{geo['height']}): detected {geo['region_count']} regions -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
