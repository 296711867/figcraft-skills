#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FigCraft 2.1 · Safe 16:9 Presentation Deck Merger (PPTX + Vector-Aware PDF).

Clean MIT-original implementation designed to eliminate common slide-merge hazards:
  - Fixed 16:9 geometry (PPTX: 13.333333 x 7.5 in; PDF: uniform 960 x 540 pt).
  - Aspect-ratio-preserving `--fit contain` default (never stretches 4:3 or portrait figures).
  - Transparent RGBA / palette PNGs safely composited onto white (never black).
  - EXIF orientation respected via `ImageOps.exif_transpose`.
  - Strict numbered prefix (`^\\d+`) or explicit `--manifest` ordering (never accidentally merges
    old backup/failed pages sitting in the directory).
  - Vector PDF preservation: when a slide input is a `.pdf` (or paired `.pdf` via
    `--prefer-vector-pdf`) and `pymupdf` is available, embeds vector PDF pages directly
    onto 960 x 540 pt 16:9 pages.
  - Honest delivery manifest: image-merged PPTX is always flagged `"delivery_mode": "image-based"`,
    never falsely labeled `"native-editable"`.
"""
from __future__ import annotations

import argparse
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from typing import Any

from PIL import Image, ImageOps

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
SLIDE_W_IN = 13.3333333333
SLIDE_H_IN = 7.5
PDF_W_PT = 960.0
PDF_H_PT = 540.0
SLIDE_ASPECT = PDF_W_PT / PDF_H_PT


def _natural_num(path: Path) -> int | None:
    m = re.match(r"^(\d+)(?:[_\-. ]|$)", path.stem)
    return int(m.group(1)) if m else None


def _load_clean_rgb(image_path: Path, bg_rgb: tuple[int, int, int] = (255, 255, 255)) -> Image.Image:
    """Open raster image safely with EXIF transpose and white alpha compositing (incl. RGB/L tRNS)."""
    try:
        with Image.open(image_path) as raw:
            im = ImageOps.exif_transpose(raw)
            has_alpha = im.mode in ("RGBA", "LA", "PA") or ("transparency" in im.info)
            if has_alpha:
                rgba = im.convert("RGBA")
                canvas = Image.new("RGBA", rgba.size, (*bg_rgb, 255))
                composited = Image.alpha_composite(canvas, rgba)
                return composited.convert("RGB")
            return im.convert("RGB")
    except Exception as exc:
        raise ValueError(f"Failed to read image {image_path}: {exc}") from exc


def _compute_placement(
    src_w: float,
    src_h: float,
    dst_w: float,
    dst_h: float,
    fit: str,
) -> tuple[float, float, float, float]:
    """Return (x, y, w, h) placement inside (dst_w, dst_h) according to fit mode."""
    if src_w <= 0 or src_h <= 0:
        raise ValueError(f"Invalid source dimensions: {src_w}x{src_h}")
    src_ratio = src_w / src_h
    dst_ratio = dst_w / dst_h
    if fit == "strict-16x9":
        if abs(src_ratio - dst_ratio) > 0.04:
            raise ValueError(f"Source aspect ratio {src_ratio:.3f} is not 16:9 ({dst_ratio:.3f}) under --fit strict-16x9")
        return 0.0, 0.0, dst_w, dst_h
    if fit == "contain":
        scale = min(dst_w / src_w, dst_h / src_h)
        w, h = src_w * scale, src_h * scale
        return (dst_w - w) / 2.0, (dst_h - h) / 2.0, w, h
    if fit == "cover":
        scale = max(dst_w / src_w, dst_h / src_h)
        w, h = src_w * scale, src_h * scale
        return (dst_w - w) / 2.0, (dst_h - h) / 2.0, w, h
    raise ValueError(f"Unknown fit mode {fit!r}; expected contain|cover|strict-16x9")


def _fit_raster_to_16x9(im: Image.Image, target_w: int = 1920, target_h: int = 1080, fit: str = "contain") -> Image.Image:
    """Normalize a raster image onto an exact 16:9 RGB canvas without distortion."""
    if fit == "strict-16x9":
        _ = _compute_placement(im.width, im.height, target_w, target_h, fit="strict-16x9")
        return im.resize((target_w, target_h), Image.Resampling.LANCZOS)
    if fit == "cover":
        return ImageOps.fit(im, (target_w, target_h), method=Image.Resampling.LANCZOS)
    # contain: preserve aspect ratio, center on white 16:9 canvas
    scale = min(target_w / im.width, target_h / im.height)
    nw = max(1, int(round(im.width * scale)))
    nh = max(1, int(round(im.height * scale)))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (target_w, target_h), (255, 255, 255))
    canvas.paste(resized, ((target_w - nw) // 2, (target_h - nh) // 2))
    return canvas


def resolve_slide_sources(
    *,
    deck_dir: Path | None = None,
    manifest_path: Path | None = None,
    prefer_vector_pdf: bool = True,
    expect_count: int | None = None,
) -> list[dict[str, Any]]:
    """Resolve ordered slide inputs from explicit manifest or strict numbered directory."""
    entries: list[dict[str, Any]] = []

    if manifest_path is not None:
        manifest_path = manifest_path.resolve()
        if not manifest_path.is_file():
            raise FileNotFoundError(f"Manifest not found: {manifest_path}")
        raw = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        slides = raw.get("slides", raw) if isinstance(raw, dict) else raw
        if not isinstance(slides, list) or not slides:
            raise ValueError("Deck manifest must contain a non-empty 'slides' list.")
        base = manifest_path.parent
        for idx, item in enumerate(slides, 1):
            if isinstance(item, str):
                p = (base / item).resolve()
                pdf_p = p.with_suffix(".pdf") if (prefer_vector_pdf and p.suffix.lower() in IMAGE_EXTS and p.with_suffix(".pdf").is_file()) else (p if p.suffix.lower() == ".pdf" else None)
                img_p = p if p.suffix.lower() in IMAGE_EXTS else None
                title = p.stem
            elif isinstance(item, dict):
                raw_img = item.get("image") or item.get("file")
                raw_pdf = item.get("pdf")
                img_p = (base / raw_img).resolve() if raw_img and Path(raw_img).suffix.lower() in IMAGE_EXTS else None
                pdf_p = (base / raw_pdf).resolve() if raw_pdf else (
                    (base / raw_img).resolve() if raw_img and Path(raw_img).suffix.lower() == ".pdf" else None
                )
                if prefer_vector_pdf and pdf_p is None and img_p is not None and img_p.with_suffix(".pdf").is_file():
                    pdf_p = img_p.with_suffix(".pdf")
                title = str(item.get("title") or (img_p or pdf_p or Path(f"slide-{idx:02d}")).stem)
            else:
                raise ValueError(f"Invalid slide manifest item at index {idx}: {item!r}")

            if img_p is not None and not img_p.is_file():
                raise FileNotFoundError(f"Missing slide image at position {idx}: {img_p}")
            if pdf_p is not None and not pdf_p.is_file():
                raise FileNotFoundError(f"Missing slide PDF at position {idx}: {pdf_p}")
            if img_p is None and pdf_p is None:
                raise ValueError(f"Slide {idx} specifies neither image nor pdf.")
            entries.append({"index": idx, "title": title, "image": img_p, "pdf": pdf_p})
    elif deck_dir is not None:
        deck_dir = deck_dir.resolve()
        search_dir = deck_dir / "images" if (deck_dir / "images").is_dir() else deck_dir
        if not search_dir.is_dir():
            raise FileNotFoundError(f"Deck directory not found: {search_dir}")

        numbered: dict[int, Path] = {}
        for p in sorted(search_dir.iterdir()):
            if not p.is_file():
                continue
            ext = p.suffix.lower()
            if ext not in IMAGE_EXTS and ext != ".pdf":
                continue
            num = _natural_num(p)
            if num is None:
                continue  # Ignore unnumbered failed/draft backups!
            if num in numbered:
                # Allow paired .png + .pdf for the same slide number; reject conflicting raster duplicates
                prev = numbered[num]
                if {prev.suffix.lower(), ext} == {".pdf", prev.suffix.lower()} or prev.suffix.lower() == ".pdf" or ext == ".pdf":
                    if prev.suffix.lower() == ".pdf" and ext in IMAGE_EXTS:
                        numbered[num] = p
                    continue
                raise ValueError(f"Duplicate numbered slide #{num}: {prev.name} vs {p.name}")
            numbered[num] = p

        if not numbered:
            raise ValueError(f"No numbered slide assets (e.g. 01-cover.png or 1.png) found in {search_dir}")

        for idx, num in enumerate(sorted(numbered), 1):
            p = numbered[num]
            img_p = p if p.suffix.lower() in IMAGE_EXTS else None
            pdf_p = p if p.suffix.lower() == ".pdf" else None
            if prefer_vector_pdf and pdf_p is None and img_p is not None and img_p.with_suffix(".pdf").is_file():
                pdf_p = img_p.with_suffix(".pdf")
            entries.append({"index": idx, "slide_number": num, "title": p.stem, "image": img_p, "pdf": pdf_p})
    else:
        raise ValueError("Provide either deck_dir or manifest_path.")

    if expect_count is not None and len(entries) != expect_count:
        raise ValueError(f"Expected {expect_count} slide(s), resolved {len(entries)}.")
    return entries


def _rasterize_pdf_first_page(pdf_path: Path, dpi: int = 180) -> Image.Image:
    try:
        import pymupdf
    except ImportError as exc:
        raise RuntimeError(f"pymupdf is required to rasterize PDF slide {pdf_path.name} into PPTX.") from exc
    with pymupdf.open(pdf_path) as doc:
        pix = doc[0].get_pixmap(dpi=dpi, alpha=False)
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def build_pptx(entries: list[dict[str, Any]], output: Path, *, fit: str = "contain") -> dict[str, Any]:
    try:
        from pptx import Presentation
        from pptx.util import Inches
    except ImportError as exc:
        raise RuntimeError("python-pptx is required for PPTX export. Install with: pip install python-pptx") from exc

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W_IN)
    prs.slide_height = Inches(SLIDE_H_IN)
    blank = prs.slide_layouts[6]

    for item in entries:
        slide = prs.slides.add_slide(blank)
        im = _load_clean_rgb(item["image"]) if item["image"] is not None else _rasterize_pdf_first_page(item["pdf"])
        if fit == "cover":
            im = _fit_raster_to_16x9(im, target_w=1920, target_h=1080, fit="cover")
            x_in, y_in, w_in, h_in = 0.0, 0.0, SLIDE_W_IN, SLIDE_H_IN
        else:
            x_in, y_in, w_in, h_in = _compute_placement(im.width, im.height, SLIDE_W_IN, SLIDE_H_IN, fit=fit)
        buf = BytesIO()
        im.save(buf, format="PNG")
        buf.seek(0)
        slide.shapes.add_picture(buf, Inches(x_in), Inches(y_in), width=Inches(w_in), height=Inches(h_in))

    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(output)
    return {
        "file": output.name,
        "slides": len(entries),
        "delivery_mode": "image-based",
        "size_in": [round(SLIDE_W_IN, 4), SLIDE_H_IN],
    }


def build_pdf(entries: list[dict[str, Any]], output: Path, *, fit: str = "contain") -> dict[str, Any]:
    """Build uniform 960 x 540 pt 16:9 PDF, preserving vector PDF pages when pymupdf is installed."""
    output.parent.mkdir(parents=True, exist_ok=True)
    pdf_pages_embedded = 0
    vector_pages = 0

    try:
        import pymupdf

        out_doc = pymupdf.open()
        for item in entries:
            page = out_doc.new_page(width=PDF_W_PT, height=PDF_H_PT)
            if item["pdf"] is not None:
                with pymupdf.open(item["pdf"]) as src_doc:
                    src_pg = src_doc[0]
                    src_rect = src_pg.rect
                    x, y, w, h = _compute_placement(src_rect.width, src_rect.height, PDF_W_PT, PDF_H_PT, fit=fit)
                    page.show_pdf_page(pymupdf.Rect(x, y, x + w, y + h), src_doc, 0)
                    pdf_pages_embedded += 1
                    # Only count as pure-vector when source PDF page embeds zero raster images
                    if len(src_pg.get_images(full=True)) == 0:
                        vector_pages += 1
            else:
                im = _load_clean_rgb(item["image"])
                if fit == "cover":
                    im = _fit_raster_to_16x9(im, target_w=1920, target_h=1080, fit="cover")
                    x, y, w, h = 0.0, 0.0, PDF_W_PT, PDF_H_PT
                else:
                    x, y, w, h = _compute_placement(im.width, im.height, PDF_W_PT, PDF_H_PT, fit=fit)
                buf = BytesIO()
                im.save(buf, format="PNG")
                page.insert_image(pymupdf.Rect(x, y, x + w, y + h), stream=buf.getvalue())
        out_doc.save(output)
        out_doc.close()
        return {
            "file": output.name,
            "pages": len(entries),
            "pdf_pages_embedded": pdf_pages_embedded,
            "vector_pages": vector_pages,
            "page_size_pt": [PDF_W_PT, PDF_H_PT],
            "backend": "pymupdf",
        }
    except ImportError:
        # Pure-Pillow fallback: normalize every frame onto 1920x1080 at 144 DPI -> exact 960x540 pt!
        frames: list[Image.Image] = []
        for item in entries:
            if item["image"] is None:
                raise RuntimeError(f"pymupdf is required to merge PDF-only slide {item['pdf']}")
            im = _load_clean_rgb(item["image"])
            frames.append(_fit_raster_to_16x9(im, target_w=1920, target_h=1080, fit=fit))
        first, *rest = frames
        first.save(output, save_all=True, append_images=rest, resolution=144.0)
        return {
            "file": output.name,
            "pages": len(entries),
            "pdf_pages_embedded": 0,
            "vector_pages": 0,
            "page_size_pt": [PDF_W_PT, PDF_H_PT],
            "backend": "pillow",
        }


def merge_deck(
    *,
    deck_dir: Path | None = None,
    manifest_path: Path | None = None,
    out_base: Path,
    fit: str = "contain",
    formats: tuple[str, ...] = ("pptx", "pdf"),
    prefer_vector_pdf: bool = True,
    expect_count: int | None = None,
) -> dict[str, Any]:
    entries = resolve_slide_sources(
        deck_dir=deck_dir,
        manifest_path=manifest_path,
        prefer_vector_pdf=prefer_vector_pdf,
        expect_count=expect_count,
    )
    out_base = Path(out_base)
    report: dict[str, Any] = {
        "engine": "FigCraft 2.1 merge_deck",
        "slide_count": len(entries),
        "fit": fit,
        "slides": [
            {
                "index": e["index"],
                "title": e["title"],
                "image": e["image"].name if e["image"] else None,
                "pdf": e["pdf"].name if e["pdf"] else None,
            }
            for e in entries
        ],
        "outputs": {},
    }
    if "pptx" in formats:
        report["outputs"]["pptx"] = build_pptx(entries, out_base.with_suffix(".pptx"), fit=fit)
    if "pdf" in formats:
        report["outputs"]["pdf"] = build_pdf(entries, out_base.with_suffix(".pdf"), fit=fit)
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="FigCraft 2.1 Safe 16:9 Deck Merger (PPTX + Vector-Aware PDF)")
    ap.add_argument("deck_dir", nargs="?", type=Path, help="Deck directory (scans images/ or dir for numbered slides)")
    ap.add_argument("--manifest", type=Path, default=None, help="Explicit JSON deck manifest specifying slide order")
    ap.add_argument("--out", type=Path, default=None, help="Output base path without extension")
    ap.add_argument("--fit", choices=["contain", "cover", "strict-16x9"], default="contain", help="Aspect-ratio handling (default: contain)")
    ap.add_argument("--format", default="pptx,pdf", help="Comma-separated formats: pptx,pdf (default: pptx,pdf)")
    ap.add_argument("--expect", type=int, default=None, help="Fail if resolved slide count differs from N")
    ap.add_argument("--no-vector-pdf", action="store_true", help="Do not prefer paired .pdf pages for PDF deck output")
    ap.add_argument("--json-out", type=Path, default=None, help="Optional JSON report path")
    args = ap.parse_args()

    if not args.deck_dir and not args.manifest:
        ap.error("Provide either a deck_dir positional argument or --manifest <deck.json>")

    formats = tuple(f.strip().lower() for f in args.format.split(",") if f.strip())
    if not formats or any(f not in ("pptx", "pdf") for f in formats):
        ap.error(f"Invalid --format {args.format!r}; use pptx, pdf, or pptx,pdf")

    if args.out is not None:
        out_base = args.out
    elif args.deck_dir is not None:
        d = args.deck_dir.resolve()
        out_base = d / d.name
    else:
        m = args.manifest.resolve()
        out_base = m.parent / m.stem

    rep = merge_deck(
        deck_dir=args.deck_dir,
        manifest_path=args.manifest,
        out_base=out_base,
        fit=args.fit,
        formats=formats,
        prefer_vector_pdf=not args.no_vector_pdf,
        expect_count=args.expect,
    )
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"[DONE] Merged {rep['slide_count']} slide(s) (fit={rep['fit']}): {list(rep['outputs'].keys())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
