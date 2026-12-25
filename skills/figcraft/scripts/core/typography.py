# -*- coding: utf-8 -*-
"""Cross-platform typography, print-width font scaling, and text measurement."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import re
from typing import Iterable


PT_PER_MM = 72.0 / 25.4  # 2.834645669...

SCI_SERIF_CANDIDATES = (
    "Cambria",
    "STIX Two Text",
    "Liberation Serif",
    "DejaVu Serif",
    "Times New Roman",
)
SCI_MATH_CANDIDATES = (
    "Cambria Math",
    "STIX Two Math",
    "STIXGeneral",
    "Cambria",
    "DejaVu Serif",
)
SANS_CANDIDATES = (
    "Arial",
    "Helvetica",
    "Liberation Sans",
    "Segoe UI",
    "DejaVu Sans",
)
CJK_SANS_CANDIDATES = (
    "Microsoft YaHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "Source Han Sans SC",
    "SimHei",
    "WenQuanYi Zen Hei",
)
CJK_SERIF_CANDIDATES = (
    "SimSun",
    "Songti SC",
    "Noto Serif CJK SC",
    "Source Han Serif SC",
    "STSong",
)


@dataclass(frozen=True)
class PrintScale:
    """Converts between target print point sizes and SVG user units."""

    width_mm: float = 180.0
    canvas_w: float = 1080.0

    @property
    def width_pt(self) -> float:
        return self.width_mm * PT_PER_MM

    @property
    def units_per_pt(self) -> float:
        return self.canvas_w / self.width_pt

    def pt_to_svg(self, target_pt: float) -> float:
        return round(target_pt * self.units_per_pt, 2)

    def svg_to_pt(self, svg_px: float) -> float:
        return round(svg_px / self.units_per_pt, 2)


def pt_to_svg(target_pt: float, canvas_w: float, width_mm: float = 180.0) -> float:
    return PrintScale(width_mm=width_mm, canvas_w=canvas_w).pt_to_svg(target_pt)


def svg_to_pt(svg_px: float, canvas_w: float, width_mm: float = 180.0) -> float:
    return PrintScale(width_mm=width_mm, canvas_w=canvas_w).svg_to_pt(svg_px)


@lru_cache(maxsize=1)
def installed_matplotlib_fonts() -> set[str]:
    try:
        from matplotlib import font_manager
        return {f.name for f in font_manager.fontManager.ttflist}
    except Exception:
        return set()


def _quote_css_font(name: str) -> str:
    if " " in name and not (name.startswith("'") or name.startswith('"')):
        return f"'{name}'"
    return name


def resolve_font_list(
    candidates: Iterable[str],
    fallback: str = "sans-serif",
    include_cjk: bool = False,
    cjk_serif: bool = False,
) -> list[str]:
    avail = installed_matplotlib_fonts()
    chain: list[str] = []
    if avail:
        for name in candidates:
            if name in avail and name not in chain:
                chain.append(name)
        if include_cjk:
            cjk_pool = CJK_SERIF_CANDIDATES if cjk_serif else CJK_SANS_CANDIDATES
            for name in cjk_pool:
                if name in avail and name not in chain:
                    chain.append(name)
    if not chain:
        chain.extend(candidates)
        if include_cjk:
            cjk_pool = CJK_SERIF_CANDIDATES if cjk_serif else CJK_SANS_CANDIDATES
            chain.extend(cjk_pool[:2])
    if fallback and fallback not in chain:
        chain.append(fallback)
    return chain


def css_font_stack(kind: str = "sci-serif", include_cjk: bool = True) -> str:
    if kind == "sci-serif":
        fonts = resolve_font_list(SCI_SERIF_CANDIDATES, fallback="serif", include_cjk=include_cjk, cjk_serif=True)
    elif kind == "sci-math":
        fonts = resolve_font_list(SCI_MATH_CANDIDATES, fallback="serif", include_cjk=False)
    elif kind == "sans":
        fonts = resolve_font_list(SANS_CANDIDATES, fallback="sans-serif", include_cjk=include_cjk, cjk_serif=False)
    elif kind == "cjk-sans":
        fonts = resolve_font_list(CJK_SANS_CANDIDATES + SANS_CANDIDATES, fallback="sans-serif", include_cjk=False)
    else:
        fonts = resolve_font_list(SANS_CANDIDATES, fallback="sans-serif", include_cjk=include_cjk)
    return ", ".join(_quote_css_font(f) for f in fonts)


def mpl_font_stack(include_cjk: bool = True) -> list[str]:
    avail = installed_matplotlib_fonts()
    preferred = list(SANS_CANDIDATES)
    if include_cjk:
        # Prefer CJK families that ship true bold weights (skip SimHei if Microsoft YaHei exists)
        cjk = [f for f in CJK_SANS_CANDIDATES if not (f == "SimHei" and "Microsoft YaHei" in avail)]
        preferred.extend(cjk)
    picked = [f for f in preferred if f in avail]
    return picked or ["DejaVu Sans"]


def has_cjk(text: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" or "\u3000" <= ch <= "\u303f" for ch in text)


def check_cjk_support(texts: Iterable[str]) -> tuple[bool, list[str]]:
    """Return (ok, warnings) checking whether CJK characters have a local font."""
    joined = "".join(t for t in texts if t)
    if not has_cjk(joined):
        return True, []
    avail = installed_matplotlib_fonts()
    if not avail:
        return True, []
    found = [f for f in (CJK_SANS_CANDIDATES + CJK_SERIF_CANDIDATES) if f in avail]
    if not found:
        return False, ["CJK characters detected, but no CJK font was found in matplotlib font registry."]
    return True, []


def find_pil_font(size: int = 18, prefer_cjk: bool = False):
    """Cross-platform PIL TrueType loader without hardcoded Windows paths."""
    from PIL import ImageFont

    candidates = (CJK_SANS_CANDIDATES + SANS_CANDIDATES) if prefer_cjk else (SANS_CANDIDATES + CJK_SANS_CANDIDATES)
    try:
        from matplotlib import font_manager
        by_name: dict[str, str] = {}
        for f in font_manager.fontManager.ttflist:
            if f.name not in by_name and f.fname.lower().endswith((".ttf", ".otf", ".ttc")):
                by_name[f.name] = f.fname
        for name in candidates:
            if name in by_name and Path(by_name[name]).is_file():
                try:
                    return ImageFont.truetype(by_name[name], size)
                except OSError:
                    continue
    except Exception:
        pass

    fallback_paths = [
        Path("C:/Windows/Fonts/msyh.ttc") if prefer_cjk else Path("C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("/System/Library/Fonts/Helvetica.ttc"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
    ]
    for p in fallback_paths:
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except OSError:
                continue
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# Character-class text width estimation & wrapping
# ---------------------------------------------------------------------------
_NARROW_CHARS = set("il1tfjrI|.,:;!'`()[]{}")
_WIDE_CHARS = set("WMQGO@#%&ΔΣΩ𝔼ℒ𝒩𝕀𝒜Â")


def char_advance(ch: str, font_size: float, bold: bool = False) -> float:
    scale = 1.06 if bold else 1.0
    code = ord(ch)
    if code > 0x2E7F:  # CJK / full-width punctuation
        return font_size * 1.0 * scale
    if ch == " ":
        return font_size * 0.28
    if ch in _NARROW_CHARS:
        return font_size * 0.35 * scale
    if ch in _WIDE_CHARS:
        return font_size * 0.78 * scale
    if "A" <= ch <= "Z":
        return font_size * 0.64 * scale
    return font_size * 0.52 * scale


def est_text_width(text: str, font_size: float, bold: bool = False) -> float:
    if not text:
        return 0.0
    return sum(char_advance(ch, font_size, bold=bold) for ch in text)


def wrap_text(text: str, max_width: float, font_size: float, bold: bool = False, max_lines: int = 3) -> list[str]:
    """Wrap English or Chinese text cleanly to stay inside max_width."""
    if not text:
        return []
    raw_lines = text.split("\n")
    out: list[str] = []
    for raw in raw_lines:
        raw = raw.strip()
        if not raw:
            continue
        if est_text_width(raw, font_size, bold=bold) <= max_width:
            out.append(raw)
            continue
        # Tokenize keeping words for Latin and individual chars for CJK
        tokens = re.findall(r"[\u4e00-\u9fff\u3000-\u303f]|[A-Za-z0-9_.\-/+()]+|\S", raw)
        cur = ""
        for tok in tokens:
            sep = "" if (not cur or has_cjk(tok) or has_cjk(cur[-1])) else " "
            cand = f"{cur}{sep}{tok}"
            if cur and est_text_width(cand, font_size, bold=bold) > max_width:
                out.append(cur)
                cur = tok
            else:
                cur = cand
        if cur:
            out.append(cur)
    if len(out) > max_lines:
        out = out[: max_lines - 1] + [" ".join(out[max_lines - 1 :])]
    return out
