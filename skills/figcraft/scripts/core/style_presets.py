# -*- coding: utf-8 -*-
"""Unified style presets and publication palettes for FigCraft 2.0.

Architecture styles (5 presets):
  - morandi  : SCI flagship default — pure white canvas & sub-box interiors,
               matte Morandi flush header bands, Cambria/STIX serif math, zero shadow.
  - academic : Classic publication schematic — white canvas, crisp blue/orange/green
               accents, fine strokes, zero shadow.
  - pastel   : Soft-flat multi-agent / AI workflow / presentation card style —
               soft tinted modules, 6-step rainbow tokens, ok/bad pills.
  - web      : Modern dark-header engineering / slide report style.
  - tech     : Dark-navy technical display with verified high-contrast grid lines
               (rendered grayscale delta >= 40 on #111A2E).

Data plot palettes (4 palettes):
  - morandi   : Deeper high-contrast Morandi series harmonized with SCI architectures.
  - nature    : Restrained high-contrast multi-method scientific palette.
  - okabe-ito : Colorblind-safe categorical palette.
  - grayscale : Print-safe monochrome with luminance spacing + linestyles/hatches.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

DEFAULT_STYLE = "morandi"
DEFAULT_DATA_PALETTE = "morandi"

# ---------------------------------------------------------------------------
# Morandi SCI Stage Color Pairs (flush header fill, border/accent, dark ink)
# ---------------------------------------------------------------------------
MORANDI_STAGES: dict[str, dict[str, str]] = {
    "sand": {
        "hdr": "#E9D9C5",
        "line": "#B89B78",
        "dark": "#7D6242",
        "soft": "#FBF6F0",
    },
    "blue": {
        "hdr": "#B4C8DC",
        "line": "#4B6F91",
        "dark": "#2B4C6F",
        "soft": "#EEF4FA",
    },
    "sage": {
        "hdr": "#C2D8CA",
        "line": "#4D7C64",
        "dark": "#2F5B46",
        "soft": "#EFF7F2",
    },
    "amber": {
        "hdr": "#E8C39E",
        "line": "#B57B45",
        "dark": "#845222",
        "soft": "#FDF6EE",
    },
    "rose": {
        "hdr": "#E2B8B4",
        "line": "#A66A65",
        "dark": "#7B4440",
        "soft": "#FCF2F1",
    },
    "lavender": {
        "hdr": "#CFC3DE",
        "line": "#7D6B99",
        "dark": "#564572",
        "soft": "#F6F3FA",
    },
}

STAGE_ORDER = ("sand", "blue", "sage", "amber", "rose", "lavender")

# ---------------------------------------------------------------------------
# Editorial Mechanism Explainer Semantic Palettes (NOT a system-arch skin;
# kept separate from _RAW_PRESETS so style_names() remains the 5 arch skins)
# ---------------------------------------------------------------------------
EXPLAINER_COLORS: dict[str, dict[str, Any]] = {
    "editorial": {
        "canvas": "#FFFFFF",
        "ink": "#192230",
        "muted": "#475569",
        "line": "#CBD5E1",
        "frame_bg": "#FAFBFC",
        "frame_border": "#B8C4D4",
        "encoder": {
            "primary": "#315E9B",
            "soft": "#EFF4FC",
            "border": "#6F95C4",
            "mid": "#B6CEE8",
            "deep": "#1D3E6E",
            "shades": ["#F6F9FD", "#DCE8F7", "#A9C6E8", "#6593C9", "#315E9B"],
        },
        "decoder": {
            "primary": "#76519B",
            "soft": "#F5F0FA",
            "border": "#9D7EC0",
            "mid": "#D2C1E6",
            "deep": "#4E3070",
            "shades": ["#FAF8FD", "#E6DCF4", "#C1A7E2", "#9672C4", "#76519B"],
        },
        "cross": {
            "primary": "#C86B19",
            "soft": "#FFF3E5",
            "border": "#DE944D",
            "mid": "#F7D1A6",
            "deep": "#8A450A",
            "shades": ["#FFFBF5", "#FDE7CC", "#F7C48B", "#E49547", "#C86B19"],
        },
        "io": {
            "primary": "#467652",
            "soft": "#EDF5E9",
            "border": "#7DA885",
            "mid": "#BBD8BE",
            "deep": "#2A5235",
        },
        "norm": {
            "primary": "#B79843",
            "soft": "#FFF5CC",
            "border": "#CFAF57",
            "deep": "#5E4810",
        },
        "neutral": {
            "fill": "#ECEFF4",
            "border": "#7C8A9E",
            "ink": "#334155",
            "mask": "#EEF1F5",
            "mask_stroke": "#CBD5E1",
        },
    },
    "sketchnote": {
        "canvas": "#FFF9EE",
        "ink": "#1F2937",
        "muted": "#57534E",
        "line": "#D6CFC2",
        "frame_bg": "#FFFDF7",
        "frame_border": "#C5BAA8",
        "encoder": {
            "primary": "#2C5F8A",
            "soft": "#EEF5FB",
            "border": "#5D8BB2",
            "mid": "#B8D2E8",
            "deep": "#1C4364",
            "shades": ["#FFFDF7", "#DCEAF6", "#A4C6E3", "#5F93C2", "#2C5F8A"],
        },
        "decoder": {
            "primary": "#6F4E8F",
            "soft": "#F6F1FA",
            "border": "#9A7CB8",
            "mid": "#D4C4E5",
            "deep": "#4B3066",
            "shades": ["#FFFDF7", "#E8DEF4", "#C3ACE0", "#9574BF", "#6F4E8F"],
        },
        "cross": {
            "primary": "#C85A42",
            "soft": "#FDF0EC",
            "border": "#DD8874",
            "mid": "#F2C0B3",
            "deep": "#8F3622",
            "shades": ["#FFFDF7", "#FBE4DC", "#F2B9A8", "#DF846B", "#C85A42"],
        },
        "io": {
            "primary": "#526B46",
            "soft": "#F1F5EC",
            "border": "#839C77",
            "mid": "#C2D3B9",
            "deep": "#364B2C",
        },
        "norm": {
            "primary": "#B58E2B",
            "soft": "#FDF3C7",
            "border": "#D4B354",
            "deep": "#5E470D",
        },
        "neutral": {
            "fill": "#F3EFE4",
            "border": "#8C8476",
            "ink": "#3F3A32",
            "mask": "#EFEAE0",
            "mask_stroke": "#D0C8B8",
        },
    },
}

DEFAULT_EXPLAINER_THEME = "editorial"


def get_explainer_palette(theme: str | None = None) -> dict[str, Any]:
    key = (theme or DEFAULT_EXPLAINER_THEME).strip().lower()
    if key not in EXPLAINER_COLORS:
        raise KeyError(f"Unknown explainer theme {key!r}; available: {list(EXPLAINER_COLORS)}")
    return deepcopy(EXPLAINER_COLORS[key])

# ---------------------------------------------------------------------------
# Required token contract for architecture skins
# ---------------------------------------------------------------------------
REQUIRED_KEYS = [
    # Canvas & header
    "page_bg", "deco", "head", "head_bg", "head_h", "head_title", "head_sub",
    "head_rule", "head_bar", "date_style", "date_edge",
    # Base ink & lines
    "ink", "muted", "faint", "line", "text_mid", "border", "alert", "alert_soft",
    # Cards & badges
    "card", "card_edge", "card_r", "fx", "badge_bg", "badge_fg",
    # Semantic primary accent (and legacy gpu_* aliases)
    "accent_fill", "accent_edge", "accent_deep", "accent_sub", "accent_soft",
    "accent_chip_bg", "accent_chip_fg",
    # Semantic neutral (and legacy cpu_* aliases)
    "neutral_fill", "neutral_edge", "neutral_chip_bg", "neutral_chip_fg",
    # Bands, arrows, notes
    "band_fill", "band_dash", "table_head", "arrow", "note_bg", "note_line",
    # Typography & radii
    "font_title", "font_body", "font_math", "font_mono", "chip_r",
]


def _with_legacy_aliases(d: dict[str, Any]) -> dict[str, Any]:
    """Attach legacy gpu_*/cpu_*/off_* keys so v1 scripts remain compatible."""
    out = deepcopy(d)
    out.setdefault("gpu_fill", out["accent_fill"])
    out.setdefault("gpu_edge", out["accent_edge"])
    out.setdefault("gpu_deep", out["accent_deep"])
    out.setdefault("gpu_sub", out["accent_sub"])
    out.setdefault("gpu_perf", out["accent_sub"])
    out.setdefault("gpu_soft", out["accent_soft"])
    out.setdefault("gpu_chip_bg", out["accent_chip_bg"])
    out.setdefault("gpu_chip_fg", out["accent_chip_fg"])
    out.setdefault("cpu_fill", out["neutral_fill"])
    out.setdefault("cpu_edge", out["neutral_edge"])
    out.setdefault("cpu_chip_bg", out["neutral_chip_bg"])
    out.setdefault("cpu_chip_fg", out["neutral_chip_fg"])
    out.setdefault("off_fill", out["band_fill"])
    out.setdefault("off_dash", out["band_dash"])
    out.setdefault("env_fill", out["accent_soft"])
    out.setdefault("env_fg", out["accent_deep"])
    return out


_RAW_PRESETS: dict[str, dict[str, Any]] = {
    "morandi": {
        "page_bg": "#FFFFFF", "deco": "none",
        "head": "plain", "head_bg": None, "head_h": 0,
        "head_title": "#1E293B", "head_sub": "#475569",
        "head_rule": False, "head_bar": None,
        "date_style": "text", "date_edge": "#94A3B8",
        "ink": "#1E293B", "muted": "#475569", "faint": "#94A3B8",
        "line": "#CBD5E1", "text_mid": "#334155", "border": "#CBD5E1",
        "alert": "#B91C1C", "alert_soft": "#FEE2E2",
        "card": "#FFFFFF", "card_edge": "#CBD5E1", "card_r": 4, "fx": "none",
        "badge_bg": "#2B4C6F", "badge_fg": "#FFFFFF",
        "accent_fill": "#EEF4FA", "accent_edge": "#4B6F91", "accent_deep": "#2B4C6F",
        "accent_sub": "#4B6F91", "accent_soft": "#B4C8DC",
        "accent_chip_bg": "#4B6F91", "accent_chip_fg": "#FFFFFF",
        "neutral_fill": "#F8FAFC", "neutral_edge": "#CBD5E1",
        "neutral_chip_bg": "#475569", "neutral_chip_fg": "#FFFFFF",
        "band_fill": "#FFFFFF", "band_dash": "5 3",
        "table_head": "#F1F5F9", "arrow": "#334155",
        "note_bg": "#F8FAFC", "note_line": "#CBD5E1",
        "font_title": "Cambria, 'STIX Two Text', 'DejaVu Serif', 'SimSun', serif",
        "font_body": "Cambria, 'STIX Two Text', 'DejaVu Serif', 'SimSun', serif",
        "font_math": "'Cambria Math', Cambria, 'STIX Two Math', 'DejaVu Serif', serif",
        "font_mono": "Consolas, 'DejaVu Sans Mono', monospace",
        "chip_r": 3,
        "stages": MORANDI_STAGES,
    },
    "academic": {
        "page_bg": "#FFFFFF", "deco": "none",
        "head": "plain", "head_bg": None, "head_h": 84,
        "head_title": "#111111", "head_sub": "#52514E",
        "head_rule": True, "head_bar": None,
        "date_style": "text", "date_edge": "#8A8984",
        "ink": "#111111", "muted": "#52514E", "faint": "#8A8984",
        "line": "#E4E3DF", "text_mid": "#3D3C39", "border": "#D8D6D0",
        "alert": "#C0392B", "alert_soft": "#FDECEC",
        "card": "#FFFFFF", "card_edge": "#D8D6D0", "card_r": 5, "fx": "none",
        "badge_bg": "#111111", "badge_fg": "#FFFFFF",
        "accent_fill": "#FDF1EC", "accent_edge": "#EB6834", "accent_deep": "#8C3D1F",
        "accent_sub": "#A05A2D", "accent_soft": "#FAE3D9",
        "accent_chip_bg": "#EB6834", "accent_chip_fg": "#FFFFFF",
        "neutral_fill": "#F4F3EF", "neutral_edge": "#B8B6B0",
        "neutral_chip_bg": "#52514E", "neutral_chip_fg": "#FFFFFF",
        "band_fill": "#FAFAF8", "band_dash": "5 3",
        "table_head": "#F4F3EF", "arrow": "#6E6D68",
        "note_bg": "#F9F8F5", "note_line": "#E4E3DF",
        "font_title": "'Times New Roman', 'DejaVu Serif', SimHei, 'Noto Sans CJK SC', serif",
        "font_body": "'Times New Roman', 'DejaVu Serif', SimSun, 'Noto Serif CJK SC', serif",
        "font_math": "'Cambria Math', 'Times New Roman', 'DejaVu Serif', serif",
        "font_mono": "Consolas, 'DejaVu Sans Mono', monospace",
        "chip_r": 3,
        "semantic_colors": {
            "primary": "#2A78D6",
            "accent": "#EB6834",
            "secondary": "#1BAF7A",
            "neutral": "#8A8984",
        },
        "semantic_tints": {
            "primary": "#F4F8FD",
            "accent": "#FFF7F0",
            "secondary": "#F2FAF7",
            "neutral": "#F4F3EF",
        },
    },
    "pastel": {
        "page_bg": "#FEFEFE", "deco": "none",
        "head": "plain", "head_bg": None, "head_h": 88,
        "head_title": "#111827", "head_sub": "#6B7280",
        "head_rule": False, "head_bar": None,
        "date_style": "text", "date_edge": "#6B7280",
        "ink": "#1F2937", "muted": "#555555", "faint": "#7F7F7F",
        "line": "#CFD8F0", "text_mid": "#333333", "border": "#DCE3F0",
        "alert": "#C22538", "alert_soft": "#FDEBF1",
        "card": "#FFFFFF", "card_edge": "#DCE3F0", "card_r": 12, "fx": "none",
        "badge_bg": "#387BCD", "badge_fg": "#FFFFFF",
        "accent_fill": "#FEEEEF", "accent_edge": "#CE5E3C", "accent_deep": "#9A4028",
        "accent_sub": "#C2410C", "accent_soft": "#FDEEE9",
        "accent_chip_bg": "#EAF6EE", "accent_chip_fg": "#15803D",
        "neutral_fill": "#F4E8FD", "neutral_edge": "#DDC9F2",
        "neutral_chip_bg": "#7C3AED", "neutral_chip_fg": "#FFFFFF",
        "band_fill": "#F8F9FE", "band_dash": "6 3",
        "table_head": "#E5F1FF", "arrow": "#404040",
        "note_bg": "#F8F9FE", "note_line": "#CFD8F0",
        "font_title": "'Microsoft YaHei', 'PingFang SC', 'Noto Sans CJK SC', 'Segoe UI', sans-serif",
        "font_body": "'Microsoft YaHei', 'PingFang SC', 'Noto Sans CJK SC', 'Segoe UI', sans-serif",
        "font_math": "'Cambria Math', 'DejaVu Serif', serif",
        "font_mono": "Consolas, 'Courier New', monospace",
        "chip_r": 10,
        "steps": [
            {"fill": "#E5F1FF", "body": "#F3F8FE", "edge": "#B9D5F5", "deep": "#387BCD", "title": "#1E40AF"},
            {"fill": "#EAF7F0", "body": "#F5FBF9", "edge": "#BFE3CF", "deep": "#289059", "title": "#15803D"},
            {"fill": "#FDEBDF", "body": "#FEF4EB", "edge": "#F3CDB4", "deep": "#E28244", "title": "#C2410C"},
            {"fill": "#F3E7FD", "body": "#FBF6FD", "edge": "#DCC8F2", "deep": "#8A64D0", "title": "#7C3AED"},
            {"fill": "#FFF1D4", "body": "#FFFCF3", "edge": "#ECD7A8", "deep": "#D59602", "title": "#B45309"},
            {"fill": "#FEE1E5", "body": "#FFF9FA", "edge": "#F2C3CA", "deep": "#D45B72", "title": "#BE123C"},
        ],
        "pills": {
            "ok": {"bg": "#EAF6EE", "edge": "#57B783", "fg": "#15803D", "arrow": "#229457"},
            "bad": {"bg": "#FDEBF1", "edge": "#EF8BA1", "fg": "#C22538", "arrow": "#D94F63"},
        },
        "semantic_colors": {
            "blue": "#387BCD",
            "green": "#289059",
            "orange": "#D97736",
            "purple": "#7C5AC2",
            "amber": "#C48A14",
            "rose": "#C8556C",
            "neutral": "#64748B",
        },
        "semantic_tints": {
            "blue": "#F3F8FE",
            "green": "#F4FBF7",
            "orange": "#FEF6EE",
            "purple": "#F9F5FE",
            "amber": "#FFFBF0",
            "rose": "#FEF4F6",
            "neutral": "#F8F9FD",
        },
    },
    "web": {
        "page_bg": "#F4F6FA", "deco": "none",
        "head": "band", "head_bg": "#0F172A", "head_h": 88,
        "head_title": "#FFFFFF", "head_sub": "#C7D2E2",
        "head_rule": False, "head_bar": None,
        "date_style": "pill", "date_edge": "#475569",
        "ink": "#0F172A", "muted": "#64748B", "faint": "#94A3B8",
        "line": "#E2E8F0", "text_mid": "#334155", "border": "#CBD5E1",
        "alert": "#DC2626", "alert_soft": "#FEE2E2",
        "card": "#FFFFFF", "card_edge": "#E2E8F0", "card_r": 12, "fx": "soft",
        "badge_bg": "#0F172A", "badge_fg": "#FFFFFF",
        "accent_fill": "#FFF7ED", "accent_edge": "#F97316", "accent_deep": "#9A3412",
        "accent_sub": "#B45309", "accent_soft": "#FFEDD5",
        "accent_chip_bg": "#F97316", "accent_chip_fg": "#FFFFFF",
        "neutral_fill": "#F8FAFC", "neutral_edge": "#CBD5E1",
        "neutral_chip_bg": "#64748B", "neutral_chip_fg": "#FFFFFF",
        "band_fill": "#FFFFFF", "band_dash": "5 3",
        "table_head": "#EEF2F7", "arrow": "#64748B",
        "note_bg": "#F8FAFC", "note_line": "#CBD5E1",
        "font_title": "'Microsoft YaHei', 'PingFang SC', 'Segoe UI', 'Noto Sans CJK SC', sans-serif",
        "font_body": "'Microsoft YaHei', 'PingFang SC', 'Segoe UI', 'Noto Sans CJK SC', sans-serif",
        "font_math": "'Cambria Math', 'DejaVu Serif', serif",
        "font_mono": "Consolas, monospace",
        "chip_r": 8,
        "semantic_colors": {
            "blue": "#2563EB",
            "green": "#059669",
            "orange": "#EA580C",
            "purple": "#7C3AED",
            "amber": "#D97706",
            "rose": "#E11D48",
            "neutral": "#475569",
        },
        "semantic_tints": {
            "blue": "#EFF6FF",
            "green": "#ECFDF5",
            "orange": "#FFF7ED",
            "purple": "#F5F3FF",
            "amber": "#FFFBEB",
            "rose": "#FFF1F2",
            "neutral": "#F8FAFC",
        },
    },
    "tech": {
        "page_bg": "#0B1220", "deco": "dots",
        "head": "plain", "head_bg": None, "head_h": 88,
        "head_title": "#F2F7FF", "head_sub": "#9FB2CC",
        "head_rule": False, "head_bar": "#22D3EE",
        "date_style": "pill", "date_edge": "#3B597A",
        "ink": "#E8F0FB", "muted": "#9FB2CC", "faint": "#6D83A3",
        # Verified >=40 rendered grayscale contrast on #111A2E after 1.2px antialiasing
        "line": "#6288B8", "text_mid": "#B9C9E2", "border": "#6288B8",
        "alert": "#F87171", "alert_soft": "#3B1722",
        "card": "#111A2E", "card_edge": "#3E5A82", "card_r": 10, "fx": "none",
        "badge_bg": "#16283F", "badge_fg": "#7DD3FC",
        "accent_fill": "#0E2A3A", "accent_edge": "#22D3EE", "accent_deep": "#A5F3FC",
        "accent_sub": "#7DD3FC", "accent_soft": "#0C3242",
        "accent_chip_bg": "#22D3EE", "accent_chip_fg": "#06202B",
        "neutral_fill": "#182338", "neutral_edge": "#4B668E",
        "neutral_chip_bg": "#3B4C68", "neutral_chip_fg": "#DBE7F7",
        "band_fill": "#0F182B", "band_dash": "6 4",
        "table_head": "#16223A", "arrow": "#7BA3D0",
        "note_bg": "#0F1930", "note_line": "#6288B8",
        "font_title": "'Segoe UI', 'Microsoft YaHei', 'Noto Sans CJK SC', sans-serif",
        "font_body": "'Segoe UI', 'Microsoft YaHei', 'Noto Sans CJK SC', sans-serif",
        "font_math": "'Cambria Math', 'DejaVu Serif', serif",
        "font_mono": "Consolas, monospace",
        "chip_r": 7,
        "semantic_colors": {
            "blue": "#38BDF8",
            "green": "#34D399",
            "orange": "#FB923C",
            "purple": "#A78BFA",
            "amber": "#FBBF24",
            "rose": "#FB7185",
            "neutral": "#6288B8",
        },
        "semantic_tints": {
            "blue": "#10253B",
            "green": "#0F2925",
            "orange": "#2B1E17",
            "purple": "#1E1938",
            "amber": "#2A2315",
            "rose": "#2D1824",
            "neutral": "#152035",
        },
    },
}

PRESETS: dict[str, dict[str, Any]] = {
    name: _with_legacy_aliases(cfg) for name, cfg in _RAW_PRESETS.items()
}

# ---------------------------------------------------------------------------
# Publication Data-Plot Palettes (Matplotlib)
# ---------------------------------------------------------------------------
DATA_PALETTES: dict[str, dict[str, Any]] = {
    "morandi": {
        "series": ["#3E6588", "#B8654C", "#487E6E", "#7C6696", "#AE8742", "#A65C74"],
        "reference": "#64748B",
        "ink": "#1E293B",
        "muted": "#475569",
        "grid": "#E2E8F0",
        "seq_cmap": "Blues",
        "div_cmap": "RdBu_r",
        "field_cmap": "cividis",
        "grayscale": False,
    },
    "nature": {
        "series": ["#0F4D92", "#C84B31", "#2E8B57", "#7A5195", "#D49A2A", "#4A5568"],
        "reference": "#6B7280",
        "ink": "#111827",
        "muted": "#4B5563",
        "grid": "#E5E7EB",
        "seq_cmap": "YlGnBu",
        "div_cmap": "coolwarm",
        "field_cmap": "viridis",
        "grayscale": False,
    },
    "okabe-ito": {
        "series": ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9"],
        "reference": "#595959",
        "ink": "#111111",
        "muted": "#4D4D4D",
        "grid": "#E5E5E5",
        "seq_cmap": "Blues",
        "div_cmap": "coolwarm",
        "field_cmap": "viridis",
        "grayscale": False,
    },
    "grayscale": {
        "series": ["#1F1F1F", "#595959", "#8C8C8C", "#3D3D3D", "#737373", "#A6A6A6"],
        "reference": "#666666",
        "ink": "#111111",
        "muted": "#444444",
        "grid": "#DDDDDD",
        "seq_cmap": "Greys",
        "div_cmap": "gray",
        "field_cmap": "gray",
        "grayscale": True,
    },
}


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def grayscale_luminance(hex_color: str) -> float:
    r, g, b = hex_to_rgb(hex_color)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def grayscale_delta(bg_hex: str, fg_hex: str) -> float:
    return abs(grayscale_luminance(fg_hex) - grayscale_luminance(bg_hex))


def style_names() -> list[str]:
    return [DEFAULT_STYLE] + [k for k in PRESETS if k != DEFAULT_STYLE]


def names() -> list[str]:
    """Alias for legacy callers."""
    return style_names()


def data_palette_names() -> list[str]:
    return list(DATA_PALETTES.keys())


def get_style(name: str | None = None) -> dict[str, Any]:
    key = (name or DEFAULT_STYLE).strip().lower()
    if key not in PRESETS:
        raise KeyError(f"Unknown style {key!r}; available: {style_names()}")
    style = deepcopy(PRESETS[key])
    missing = [k for k in REQUIRED_KEYS if k not in style]
    if missing:
        raise AssertionError(f"Style {key!r} missing required tokens: {missing}")
    return style


def get_data_palette(name: str | None = None) -> dict[str, Any]:
    key = (name or DEFAULT_DATA_PALETTE).strip().lower()
    if key not in DATA_PALETTES:
        raise KeyError(f"Unknown data palette {key!r}; available: {data_palette_names()}")
    return deepcopy(DATA_PALETTES[key])


if __name__ == "__main__":
    print("Architecture styles:")
    for sname in style_names():
        st = get_style(sname)
        d_line = grayscale_delta(st["card"], st["line"])
        print(f"  {sname:10s} bg={st['page_bg']} card={st['card']} line_delta={d_line:5.1f} fx={st['fx']}")
    print("Data palettes:")
    for pname in data_palette_names():
        pal = get_data_palette(pname)
        print(f"  {pname:10s} series={pal['series'][:4]} grayscale={pal['grayscale']}")
