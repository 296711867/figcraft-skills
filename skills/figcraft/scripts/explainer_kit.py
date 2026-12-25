#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FigCraft 2.1 · Pure-Vector Editorial Mechanism Explainer Engine.

Builds publication-grade, 30-second-comprehension mechanism explainer diagrams
with concrete running examples, mathematically verified attention matrices &
output probability distributions, port-aware topology graphs, and strict
print-width typography (>= 6.0 pt at 180 mm).

Supported layouts:
  - encoder-decoder : Two-tower Transformer-style editorial overview with
                      concrete translation example, Encoder/Decoder stacks,
                      explicit residual bypass + LayerNorm, Encoder Memory,
                      Cross-attention Q/K/V routing, next-token probability
                      bars & table, and bottom Key Contribution comparison.
  - mechanism-flow  : Step-by-step mathematical walkthrough (e.g. Scaled
                      Dot-Product Self-Attention) with live-computed QK^T/sqrt(d_k),
                      Softmax weights, and weighted aggregation (supports both
                      `editorial` and `sketchnote` themes).
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import math
from pathlib import Path
import sys
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from core.glyphs import (  # noqa: E402
    glyph_attention_matrix,
    glyph_causal_attention,
    glyph_cross_attention,
    glyph_embedding_memory,
    glyph_mlp_network,
    glyph_parallel_attention,
    glyph_position_encoding,
    glyph_probability_bars,
    glyph_probability_table,
    glyph_qkv_projection,
    glyph_recurrent_chain,
)
from core.style_presets import get_explainer_palette  # noqa: E402
from core.svg_primitives import esc, math_line, svg_open, txt, wire_line, wire_ortho  # noqa: E402
from core.typography import PrintScale, css_font_stack, est_text_width  # noqa: E402
import export_and_lint  # noqa: E402

FORBIDDEN_TYPOS = ("Recurence", "Tranformer", "Atention", "Sofmax", "Positonal")


# ---------------------------------------------------------------------------
# Exact Mathematical Helpers (zero fabricated numbers!)
# ---------------------------------------------------------------------------
def _softmax_rows(mat: list[list[float]], mask_upper: bool = False) -> list[list[float]]:
    out: list[list[float]] = []
    for r, row in enumerate(mat):
        active = [float(v) for c, v in enumerate(row) if not (mask_upper and c > r)]
        if not active:
            out.append([0.0] * len(row))
            continue
        m = max(active)
        exps = [0.0 if (mask_upper and c > r) else math.exp(float(v) - m) for c, v in enumerate(row)]
        denom = sum(exps) or 1.0
        out.append([e / denom for e in exps])
    return out


def compute_scaled_dot_product_attention(
    q_mat: list[list[float]],
    k_mat: list[list[float]],
    v_mat: list[list[float]],
    *,
    causal_mask: bool = False,
) -> dict[str, Any]:
    """Compute exact scores = Q K^T / sqrt(d_k), A = softmax(scores + M), Z = A V."""
    if not q_mat or not k_mat or not v_mat:
        raise ValueError("Q, K, V matrices must be non-empty")
    d_k = len(q_mat[0])
    if d_k <= 0 or any(len(r) != d_k for r in q_mat) or any(len(r) != d_k for r in k_mat):
        raise ValueError("Q and K must share a positive feature dimension d_k")
    if len(k_mat) != len(v_mat):
        raise ValueError("K and V must have the same number of key/value positions")
    scale = math.sqrt(float(d_k))
    scores: list[list[float]] = []
    for q_row in q_mat:
        s_row = [sum(float(a) * float(b) for a, b in zip(q_row, k_row)) / scale for k_row in k_mat]
        scores.append(s_row)
    weights = _softmax_rows(scores, mask_upper=causal_mask)
    d_v = len(v_mat[0])
    output: list[list[float]] = []
    for w_row in weights:
        o_row = [sum(w_row[j] * float(v_mat[j][c]) for j in range(len(v_mat))) for c in range(d_v)]
        output.append(o_row)
    return {"d_k": d_k, "scores": scores, "weights": weights, "output": output}


def validate_attention_matrix(
    weights: list[list[float]],
    *,
    causal: bool = False,
    expected_shape: tuple[int, int] | None = None,
    name: str = "attention",
) -> list[str]:
    issues: list[str] = []
    if not weights or not isinstance(weights, list) or not isinstance(weights[0], list):
        return [f"{name}: weights must be a non-empty 2D list"]
    rows, cols = len(weights), len(weights[0])
    if any(len(r) != cols for r in weights):
        issues.append(f"{name}: ragged matrix row lengths")
    if expected_shape and (rows, cols) != expected_shape:
        issues.append(f"{name}: expected shape {expected_shape}, got {(rows, cols)}")
    if causal and rows != cols:
        issues.append(f"{name}: causal attention matrix must be square, got {(rows, cols)}")
    for r, row in enumerate(weights):
        s = 0.0
        for c, val in enumerate(row):
            fv = float(val)
            if not math.isfinite(fv) or fv < -1e-9:
                issues.append(f"{name}[{r},{c}]: negative or non-finite weight {val!r}")
            if causal and c > r and abs(fv) > 1e-6:
                issues.append(f"{name}[{r},{c}]: future-token leakage ({fv:.4f} > 0) in causal mask")
            s += fv
        if abs(s - 1.0) > 1e-2:
            issues.append(f"{name} row {r}: weights sum to {s:.4f} (expected 1.0)")
    return issues


def validate_probability_distribution(tokens: list[str], probs: list[float]) -> list[str]:
    issues: list[str] = []
    if not tokens or len(tokens) != len(probs):
        return ["output_distribution: tokens and probabilities must have equal non-zero length"]
    total = 0.0
    for tok, p in zip(tokens, probs):
        fp = float(p)
        if not math.isfinite(fp) or fp < 0.0 or fp > 1.0:
            issues.append(f"output_distribution[{tok!r}]: invalid probability {p!r}")
        total += fp
    if abs(total - 1.0) > 1e-2:
        issues.append(f"output_distribution: probabilities sum to {total:.4f} (expected 1.0)")
    return issues


# ---------------------------------------------------------------------------
# Pure-Vector Reusable Visual Helpers (zero Unicode icon dependency)
# ---------------------------------------------------------------------------
def _plus_circle(cx: float, cy: float, r: float = 13.0, stroke: str = "#192230", fill: str = "#FFFFFF") -> str:
    arm = r * 0.48
    return "\n".join(
        [
            f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>',
            f'  <line x1="{cx-arm:.1f}" y1="{cy:.1f}" x2="{cx+arm:.1f}" y2="{cy:.1f}" stroke="{stroke}" stroke-width="1.9" stroke-linecap="round"/>',
            f'  <line x1="{cx:.1f}" y1="{cy-arm:.1f}" x2="{cx:.1f}" y2="{cy+arm:.1f}" stroke="{stroke}" stroke-width="1.9" stroke-linecap="round"/>',
        ]
    )


def _check_badge(x: float, y: float, size: float = 18.0, bg: str = "#467652") -> str:
    cx, cy = x + size / 2.0, y + size / 2.0
    return "\n".join(
        [
            f'  <rect x="{x:.1f}" y="{y:.1f}" width="{size:.1f}" height="{size:.1f}" rx="4.0" fill="{bg}"/>',
            f'  <path d="M {cx-4.8:.1f},{cy+0.2:.1f} L {cx-1.4:.1f},{cy+3.8:.1f} L {cx+5.0:.1f},{cy-3.8:.1f}" '
            f'fill="none" stroke="#FFFFFF" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>',
        ]
    )


def _vec_strip(x: float, y: float, w: float, h: float, shades: list[str], stroke: str) -> str:
    n = len(shades)
    cw = w / max(1, n)
    elems = []
    for i, col in enumerate(shades):
        elems.append(
            f'  <rect x="{x + i * cw:.1f}" y="{y:.1f}" width="{cw:.1f}" height="{h:.1f}" fill="{col}" stroke="#FFFFFF" stroke-width="0.8"/>'
        )
    elems.append(f'  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="2.0" fill="none" stroke="{stroke}" stroke-width="1.1"/>')
    return "\n".join(elems)


def _token_pills_box(
    x: float,
    y: float,
    w: float,
    h: float,
    tokens: list[str],
    *,
    border: str,
    fill: str,
    pill_fill: str,
    pill_border: str,
    ink: str,
    font: str,
    font_size: float = 17.2,
    rows: int = 2,
) -> str:
    elems = [f'  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="8.0" fill="{fill}" stroke="{border}" stroke-width="1.25"/>']
    if not tokens:
        return "\n".join(elems)
    n_rows = max(1, min(rows, len(tokens)))
    per_row = math.ceil(len(tokens) / n_rows)
    row_h = (h - 12.0) / n_rows
    for r in range(n_rows):
        chunk = tokens[r * per_row : (r + 1) * per_row]
        if not chunk:
            continue
        gap = 6.0
        pad_x = 10.0
        pw = (w - 2 * pad_x - (len(chunk) - 1) * gap) / len(chunk)
        ph = min(28.0, row_h - 4.0)
        py = y + 6.0 + r * row_h + (row_h - ph) / 2.0
        for c, tok in enumerate(chunk):
            px = x + pad_x + c * (pw + gap)
            elems.append(
                f'  <rect x="{px:.1f}" y="{py:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="4.5" '
                f'fill="{pill_fill}" stroke="{pill_border}" stroke-width="1.0"/>'
            )
            elems.append(txt(px + pw / 2.0, py + ph * 0.72, tok, size=font_size, weight="600", fill=ink, anchor="middle", font=font))
    return "\n".join(elems)


# ---------------------------------------------------------------------------
# Built-in Validated Demo Specifications
# ---------------------------------------------------------------------------
def demo_transformer_spec() -> dict[str, Any]:
    """Flagship Hero 04 spec: mathematically consistent EN->FR Transformer explainer."""
    return {
        "type": "explainer",
        "layout": "encoder-decoder",
        "theme": "editorial",
        "width_mm": 180.0,
        "title": "Transformer: Attention Is All You Need",
        "language": "en",
        "legend": {
            "self_attention": "Self-attention: tokens interact within the same sequence",
            "cross_attention": "Cross-attention: decoder attends to encoder memory",
        },
        "source": {
            "paper": "Vaswani et al., Attention Is All You Need (NeurIPS 2017, arXiv:1706.03762)",
            "sections": ["3.1", "3.2", "3.5", "4"],
        },
        "example": {
            "task": "EN -> FR",
            "source_label": "Source tokens (EN)",
            "source_tokens": ["I", "see", "the", "cat", "right", "now"],
            "target_label": "Target prefix (FR, shifted)",
            "target_prefix": ["<bos>", "je", "vois", "le"],
            "synthetic": True,
            "disclosure": "Illustrative values",
        },
        "encoder_layers": 6,
        "decoder_layers": 6,
        "self_attention_weights": [
            [0.44, 0.34, 0.08, 0.06, 0.04, 0.04],
            [0.24, 0.38, 0.14, 0.14, 0.05, 0.05],
            [0.06, 0.12, 0.36, 0.36, 0.05, 0.05],
            [0.06, 0.24, 0.24, 0.34, 0.06, 0.06],
            [0.04, 0.12, 0.08, 0.16, 0.32, 0.28],
            [0.04, 0.10, 0.06, 0.12, 0.28, 0.40],
        ],
        "masked_self_attention_weights": [
            [1.00, 0.00, 0.00, 0.00],
            [0.34, 0.66, 0.00, 0.00],
            [0.14, 0.42, 0.44, 0.00],
            [0.08, 0.20, 0.34, 0.38],
        ],
        "cross_attention_weights": [
            [0.30, 0.22, 0.14, 0.14, 0.10, 0.10],
            [0.62, 0.16, 0.08, 0.06, 0.04, 0.04],
            [0.14, 0.60, 0.10, 0.08, 0.04, 0.04],
            [0.05, 0.08, 0.34, 0.43, 0.05, 0.05],
        ],
        "output_distribution": {
            "tokens": ["chat", "petit", "tapis", "chien", "<eos>", "other"],
            "probabilities": [0.62, 0.14, 0.08, 0.05, 0.02, 0.09],
        },
        "cross_wiring": {
            "Q_from": "dec_masked_norm",
            "K_from": "encoder_memory",
            "V_from": "encoder_memory",
        },
        "show_comparison": True,
        "comparison": {
            "heading": "Key Contribution: Replace Recurrence with Attention",
            "rnn_title": "RNN (sequential)",
            "rnn_caption": "Step-by-step state · hard to parallelize",
            "transformer_title": "Transformer (parallel)",
            "transformer_caption": "All positions attend in parallel during training",
            "bullets": [
                "O(1) path between any two positions",
                "Direct long-range context modeling",
                "Parallelizable training across tokens",
            ],
        },
    }


def demo_attention_mechanism_spec(theme: str = "sketchnote") -> dict[str, Any]:
    """Second validated layout (`mechanism-flow`): live-computed Scaled Dot-Product Self-Attention."""
    return {
        "type": "explainer",
        "layout": "mechanism-flow",
        "theme": theme,
        "width_mm": 180.0,
        "title": "How Scaled Dot-Product Self-Attention Computes Context",
        "subtitle": "Every token scores all keys, normalizes via Softmax, and aggregates values",
        "language": "en",
        "source": {
            "paper": "Vaswani et al., Attention Is All You Need (Section 3.2.1)",
            "sections": ["3.2.1"],
        },
        "tokens": ["I", "love", "deep", "AI"],
        "causal_mask": False,
        "Q": [
            [1.4, 0.2, 0.6, 0.1],
            [0.4, 1.5, 0.5, 0.2],
            [0.2, 0.6, 1.6, 1.0],
            [0.1, 0.3, 1.1, 1.7],
        ],
        "K": [
            [1.3, 0.3, 0.4, 0.2],
            [0.5, 1.4, 0.4, 0.3],
            [0.2, 0.5, 1.5, 0.9],
            [0.1, 0.2, 1.0, 1.6],
        ],
        "V": [
            [0.9, 0.1, 0.2],
            [0.2, 0.8, 0.3],
            [0.1, 0.4, 0.9],
            [0.2, 0.3, 0.8],
        ],
        "takeaway": "Self-Attention = every token decides where to look (A) and what to aggregate (AV)",
    }


# ---------------------------------------------------------------------------
# ExplainerFigure Engine
# ---------------------------------------------------------------------------
class ExplainerFigure:
    """Declarative pure-vector Editorial Mechanism Explainer figure builder."""

    def __init__(self, spec: dict[str, Any]) -> None:
        self.spec = deepcopy(spec)
        self.layout = str(spec.get("layout", "encoder-decoder")).strip().lower()
        self.theme = str(spec.get("theme", "editorial")).strip().lower()
        self.width_mm = float(spec.get("width_mm", 180.0))
        self.pal = get_explainer_palette(self.theme)
        self.font_sans = css_font_stack("cjk-sans")
        self.font_math = css_font_stack("sci-math")
        self.strict_font_floor = bool(spec.get("strict_font_floor", True))
        if self.layout not in ("encoder-decoder", "mechanism-flow"):
            raise ValueError(f"Unsupported explainer layout {self.layout!r}; use 'encoder-decoder' or 'mechanism-flow'.")

    @classmethod
    def from_spec(cls, spec: dict[str, Any]) -> "ExplainerFigure":
        return cls(spec)

    # ------------------------------------------------------------------
    # Port-Aware Topology & Scientific Integrity Validation
    # ------------------------------------------------------------------
    def resolve_topology(self) -> dict[str, Any]:
        if self.layout == "encoder-decoder":
            cw = self.spec.get("cross_wiring", {})
            q_src = str(cw.get("Q_from", "dec_masked_norm"))
            k_src = str(cw.get("K_from", "encoder_memory"))
            v_src = str(cw.get("V_from", "encoder_memory"))
            nodes = [
                "source_tokens",
                "source_embedding",
                "source_pos_enc",
                "source_pos_add",
                "enc_self_attn",
                "enc_self_norm",
                "enc_ffn",
                "enc_ffn_norm",
                "encoder_memory",
                "target_prefix",
                "target_pos_enc",
                "target_pos_add",
                "dec_masked_attn",
                "dec_masked_norm",
                "dec_cross_attn",
                "dec_cross_norm",
                "dec_ffn",
                "dec_ffn_norm",
                "linear_softmax",
                "output_probs",
            ]
            edges = [
                {"id": "e01_src_tok_emb", "from": "source_tokens", "from_port": "bottom", "to": "source_embedding", "to_port": "top", "kind": "data"},
                {"id": "e02_src_emb_add", "from": "source_embedding", "from_port": "bottom", "to": "source_pos_add", "to_port": "top", "kind": "data"},
                {"id": "e03_src_pe_add", "from": "source_pos_enc", "from_port": "right", "to": "source_pos_add", "to_port": "left", "kind": "data"},
                {"id": "e04_src_to_enc", "from": "source_pos_add", "from_port": "bottom", "to": "enc_self_attn", "to_port": "in", "kind": "self_attn"},
                {"id": "e05_enc_sa_main", "from": "enc_self_attn", "from_port": "bottom", "to": "enc_self_norm", "to_port": "main_in", "kind": "self_attn"},
                {"id": "e06_enc_sa_res", "from": "source_pos_add", "from_port": "res_tap", "to": "enc_self_norm", "to_port": "residual_in", "kind": "residual"},
                {"id": "e07_enc_norm_ffn", "from": "enc_self_norm", "from_port": "bottom", "to": "enc_ffn", "to_port": "top", "kind": "data"},
                {"id": "e08_enc_ffn_main", "from": "enc_ffn", "from_port": "bottom", "to": "enc_ffn_norm", "to_port": "main_in", "kind": "data"},
                {"id": "e09_enc_ffn_res", "from": "enc_self_norm", "from_port": "res_tap", "to": "enc_ffn_norm", "to_port": "residual_in", "kind": "residual"},
                {"id": "e10_enc_to_mem", "from": "enc_ffn_norm", "from_port": "bottom", "to": "encoder_memory", "to_port": "left", "kind": "data"},
                {"id": "e11_tgt_to_add", "from": "target_prefix", "from_port": "top", "to": "target_pos_add", "to_port": "left", "kind": "data"},
                {"id": "e12_tgt_pe_add", "from": "target_pos_enc", "from_port": "left", "to": "target_pos_add", "to_port": "right", "kind": "data"},
                {"id": "e13_tgt_to_dec", "from": "target_pos_add", "from_port": "top", "to": "dec_masked_attn", "to_port": "bottom", "kind": "self_attn"},
                {"id": "e14_dec_msa_main", "from": "dec_masked_attn", "from_port": "top", "to": "dec_masked_norm", "to_port": "main_in", "kind": "self_attn"},
                {"id": "e15_dec_msa_res", "from": "target_pos_add", "from_port": "res_tap", "to": "dec_masked_norm", "to_port": "residual_in", "kind": "residual"},
                {"id": "e16_cross_q", "from": q_src, "from_port": "top", "to": "dec_cross_attn", "to_port": "Q", "kind": "data"},
                {"id": "e17_cross_k", "from": k_src, "from_port": "out_k", "to": "dec_cross_attn", "to_port": "K", "kind": "cross_attn"},
                {"id": "e18_cross_v", "from": v_src, "from_port": "out_v", "to": "dec_cross_attn", "to_port": "V", "kind": "cross_attn"},
                {"id": "e19_dec_ca_main", "from": "dec_cross_attn", "from_port": "top", "to": "dec_cross_norm", "to_port": "main_in", "kind": "cross_attn"},
                {"id": "e20_dec_ca_res", "from": "dec_masked_norm", "from_port": "res_tap", "to": "dec_cross_norm", "to_port": "residual_in", "kind": "residual"},
                {"id": "e21_dec_ca_ffn", "from": "dec_cross_norm", "from_port": "top", "to": "dec_ffn", "to_port": "bottom", "kind": "data"},
                {"id": "e22_dec_ffn_main", "from": "dec_ffn", "from_port": "top", "to": "dec_ffn_norm", "to_port": "main_in", "kind": "data"},
                {"id": "e23_dec_ffn_res", "from": "dec_cross_norm", "from_port": "res_tap", "to": "dec_ffn_norm", "to_port": "residual_in", "kind": "residual"},
                {"id": "e24_dec_to_lin", "from": "dec_ffn_norm", "from_port": "right", "to": "linear_softmax", "to_port": "left", "kind": "data"},
                {"id": "e25_lin_to_prob", "from": "linear_softmax", "from_port": "bottom", "to": "output_probs", "to_port": "top", "kind": "data"},
            ]
            return {"layout": self.layout, "nodes": nodes, "edges": edges}

        # mechanism-flow layout
        nodes = [
            "input_tokens",
            "proj_q",
            "proj_k",
            "proj_v",
            "scaled_scores",
            "softmax_weights",
            "context_output",
        ]
        edges = [
            {"id": "m01_in_q", "from": "input_tokens", "from_port": "right", "to": "proj_q", "to_port": "left", "kind": "data"},
            {"id": "m02_in_k", "from": "input_tokens", "from_port": "right", "to": "proj_k", "to_port": "left", "kind": "data"},
            {"id": "m03_in_v", "from": "input_tokens", "from_port": "right", "to": "proj_v", "to_port": "left", "kind": "data"},
            {"id": "m04_q_scores", "from": "proj_q", "from_port": "right", "to": "scaled_scores", "to_port": "Q", "kind": "self_attn"},
            {"id": "m05_k_scores", "from": "proj_k", "from_port": "right", "to": "scaled_scores", "to_port": "K", "kind": "self_attn"},
            {"id": "m06_scores_soft", "from": "scaled_scores", "from_port": "right", "to": "softmax_weights", "to_port": "in", "kind": "self_attn"},
            {"id": "m07_soft_out", "from": "softmax_weights", "from_port": "right", "to": "context_output", "to_port": "A", "kind": "self_attn"},
            {"id": "m08_v_out", "from": "proj_v", "from_port": "right", "to": "context_output", "to_port": "V", "kind": "data"},
        ]
        return {"layout": self.layout, "nodes": nodes, "edges": edges}

    def validate_science(self) -> dict[str, Any]:
        """Validate scientific & mathematical invariants before rendering."""
        issues: list[str] = []
        if self.layout == "encoder-decoder":
            enc_l = int(self.spec.get("encoder_layers", 0))
            dec_l = int(self.spec.get("decoder_layers", 0))
            if enc_l <= 0 or dec_l <= 0:
                issues.append(f"encoder_layers ({enc_l}) and decoder_layers ({dec_l}) must be positive integers.")

            src_toks = self.spec.get("example", {}).get("source_tokens", [])
            tgt_toks = self.spec.get("example", {}).get("target_prefix", [])
            sa = self.spec.get("self_attention_weights", [])
            issues.extend(validate_attention_matrix(sa, causal=False, expected_shape=(len(src_toks), len(src_toks)) if src_toks else None, name="self_attention"))

            msa = self.spec.get("masked_self_attention_weights", [])
            issues.extend(validate_attention_matrix(msa, causal=True, expected_shape=(len(tgt_toks), len(tgt_toks)) if tgt_toks else None, name="masked_self_attention"))

            ca = self.spec.get("cross_attention_weights", [])
            expected_ca = (len(tgt_toks), len(src_toks)) if (tgt_toks and src_toks) else None
            issues.extend(validate_attention_matrix(ca, causal=False, expected_shape=expected_ca, name="cross_attention"))

            dist = self.spec.get("output_distribution", {})
            issues.extend(validate_probability_distribution(dist.get("tokens", []), dist.get("probabilities", [])))

            # Strictly validate canonical Cross-Attention Q/K/V sources (no feedback loops or swaps!)
            cw = self.spec.get("cross_wiring", {})
            q_src = str(cw.get("Q_from", "dec_masked_norm"))
            k_src = str(cw.get("K_from", "encoder_memory"))
            v_src = str(cw.get("V_from", "encoder_memory"))
            if q_src != "dec_masked_norm":
                issues.append(f"Cross-attention Q must come from 'dec_masked_norm', got {q_src!r}")
            if k_src != "encoder_memory" or v_src != "encoder_memory":
                issues.append(f"Cross-attention K and V must come from 'encoder_memory', got K={k_src!r}, V={v_src!r}")
        else:
            tokens = self.spec.get("tokens", [])
            q_mat = self.spec.get("Q", [])
            k_mat = self.spec.get("K", [])
            v_mat = self.spec.get("V", [])
            if not (2 <= len(tokens) <= 5):
                issues.append(f"mechanism-flow supports 2 to 5 tokens for print-legible layout, got {len(tokens)}.")
            if len(tokens) != len(q_mat) or len(q_mat) != len(k_mat) or len(k_mat) != len(v_mat):
                issues.append("tokens, Q, K, V must all have matching sequence length.")
            elif v_mat and not (1 <= len(v_mat[0]) <= 4):
                issues.append(f"mechanism-flow supports value dimension d_v between 1 and 4, got {len(v_mat[0])}.")
            else:
                try:
                    res = compute_scaled_dot_product_attention(q_mat, k_mat, v_mat, causal_mask=bool(self.spec.get("causal_mask", False)))
                    issues.extend(validate_attention_matrix(res["weights"], causal=bool(self.spec.get("causal_mask", False)), name="computed_softmax"))
                except Exception as exc:
                    issues.append(f"Scaled dot-product computation error: {exc}")

        # Typo guard across all string values in spec
        raw_blob = json.dumps(self.spec, ensure_ascii=False)
        for bad in FORBIDDEN_TYPOS:
            if bad.lower() in raw_blob.lower():
                issues.append(f"Forbidden spelling error detected in spec: {bad!r}")

        return {"ok": len(issues) == 0, "issues": issues}

    def validate_topology(self) -> dict[str, Any]:
        topo = self.resolve_topology()
        sci = self.validate_science()
        issues = list(sci["issues"])
        node_set = set(topo["nodes"])
        seen_eids: set[str] = set()
        for ed in topo["edges"]:
            if ed["id"] in seen_eids:
                issues.append(f"Duplicate edge ID {ed['id']!r}")
            seen_eids.add(ed["id"])
            if ed["from"] not in node_set or ed["to"] not in node_set:
                issues.append(f"Edge {ed['id']!r} references unknown node ({ed['from']} -> {ed['to']})")
        return {
            "ok": len(issues) == 0,
            "layout": self.layout,
            "node_count": len(topo["nodes"]),
            "edge_count": len(topo["edges"]),
            "issues": issues,
        }

    # ------------------------------------------------------------------
    # SVG Builders
    # ------------------------------------------------------------------
    def build_svg(self) -> str:
        sci = self.validate_science()
        if not sci["ok"]:
            raise ValueError("Scientific validation failed: " + "; ".join(sci["issues"]))
        if self.layout == "encoder-decoder":
            return self._build_encoder_decoder_svg()
        return self._build_mechanism_flow_svg()

    def _build_encoder_decoder_svg(self) -> str:
        p = self.pal
        enc = p["encoder"]
        dec = p["decoder"]
        crs = p["cross"]
        io = p["io"]
        nrm = p["norm"]
        neu = p["neutral"]
        ink = p["ink"]
        muted = p["muted"]
        ff = self.font_sans

        # Consume resolved port-aware topology as single source of truth for drawn connectors
        topo = self.resolve_topology()
        edge_by_id = {e["id"]: e for e in topo["edges"]}
        assert edge_by_id["e16_cross_q"]["from"] == "dec_masked_norm" and edge_by_id["e16_cross_q"]["to_port"] == "Q"
        assert edge_by_id["e17_cross_k"]["from"] == "encoder_memory" and edge_by_id["e17_cross_k"]["to_port"] == "K"
        assert edge_by_id["e18_cross_v"]["from"] == "encoder_memory" and edge_by_id["e18_cross_v"]["to_port"] == "V"
        assert edge_by_id["e10_enc_to_mem"]["from_port"] == "bottom" and edge_by_id["e11_tgt_to_add"]["to_port"] == "left"

        show_comp = bool(self.spec.get("show_comparison", True))
        W = 1440.0
        H = 1010.0 if show_comp else 842.0

        extra_markers = {
            "arr-enc": enc["primary"],
            "arr-dec": dec["primary"],
            "arr-crs": crs["primary"],
            "arr-io": io["primary"],
            "arr-ink": ink,
        }
        lines = svg_open(
            W,
            H,
            bg=p["canvas"],
            title=self.spec.get("title", "Transformer: Attention Is All You Need"),
            desc="Pure-vector editorial mechanism explainer generated by FigCraft 2.1",
            extra_markers=extra_markers,
            slug="explainer-transformer",
        )

        # ---- 1. Header & Inline Semantic Legend ----
        title = str(self.spec.get("title", "Transformer: Attention Is All You Need"))
        leg = self.spec.get("legend", {})
        leg_sa = str(leg.get("self_attention", "Self-attention: tokens interact within the same sequence"))
        leg_ca = str(leg.get("cross_attention", "Cross-attention: decoder attends to encoder memory"))

        lines.append('  <g id="hero-title">')
        lines.append(txt(W / 2.0, 48.0, title, size=40.0, weight="700", fill=ink, anchor="middle", font=ff))
        lines.append(wire_line(198.0, 80.0, 236.0, 80.0, color=enc["primary"], marker="arr-enc", width=2.4))
        lines.append(txt(246.0, 86.0, leg_sa, size=17.4, weight="600", fill=ink, anchor="start", font=ff))
        lines.append(wire_line(796.0, 80.0, 834.0, 80.0, color=crs["primary"], marker="arr-crs", width=2.4))
        lines.append(txt(844.0, 86.0, leg_ca, size=17.4, weight="600", fill=ink, anchor="start", font=ff))
        lines.append("  </g>")

        # ---- 2. Column 1: Source Input Pipeline (x = 28..246) ----
        ex = self.spec.get("example", {})
        src_toks = list(ex.get("source_tokens", ["the", "cat", "sat", "on", "the", "mat"]))
        src_label = str(ex.get("source_label", "Source tokens (EN)"))

        lines.append('  <g id="source-pipeline">')
        lines.append(txt(137.0, 140.0, src_label, size=18.5, weight="700", fill=ink, anchor="middle", font=ff))
        lines.append(
            _token_pills_box(
                28.0, 152.0, 218.0, 74.0, src_toks,
                border=p["frame_border"], fill="#F8FAFC",
                pill_fill="#FFFFFF", pill_border=enc["border"],
                ink=ink, font=ff, font_size=17.2, rows=2,
            )
        )
        lines.append(wire_line(137.0, 226.0, 137.0, 260.0, color=ink, marker="arr-ink", width=1.8))

        lines.append(f'  <rect x="46.0" y="264.0" width="182.0" height="58.0" rx="9.0" fill="{io["soft"]}" stroke="{io["border"]}" stroke-width="1.5"/>')
        lines.append(txt(137.0, 290.0, "Token", size=18.0, weight="700", fill=io["deep"], anchor="middle", font=ff))
        lines.append(txt(137.0, 311.0, "embedding", size=18.0, weight="700", fill=io["deep"], anchor="middle", font=ff))

        add_cx, add_cy = 186.0, 384.0
        lines.append(wire_ortho([(137.0, 322.0), (137.0, 348.0), (add_cx, 348.0), (add_cx, add_cy - 17.0)], color=ink, marker="arr-ink", width=1.8, radius=5.0))

        lines.append(f'  <rect x="28.0" y="346.0" width="118.0" height="92.0" rx="9.0" fill="{dec["soft"]}" stroke="{dec["border"]}" stroke-width="1.4"/>')
        lines.append(txt(87.0, 370.0, "Positional", size=17.2, weight="700", fill=dec["deep"], anchor="middle", font=ff))
        lines.append(txt(87.0, 391.0, "encoding", size=17.2, weight="700", fill=dec["deep"], anchor="middle", font=ff))
        lines.append(glyph_position_encoding(34.0, 398.0, 106.0, 34.0, color=dec["primary"]))
        lines.append(wire_line(146.0, add_cy, add_cx - 17.0, add_cy, color=ink, marker="arr-ink", width=1.8))
        lines.append(_plus_circle(add_cx, add_cy, r=14.5, stroke=ink, fill="#FFFFFF"))

        lines.append(wire_line(add_cx, add_cy + 15.0, add_cx, 464.0, color=ink, marker="arr-ink", width=1.8))
        lines.append(_vec_strip(34.0, 468.0, 86.0, 26.0, [enc["shades"][4], enc["shades"][2], enc["shades"][3], enc["shades"][1]], enc["primary"]))
        lines.append(_vec_strip(130.0, 468.0, 86.0, 26.0, [enc["shades"][3], enc["shades"][1], enc["shades"][4], enc["shades"][2]], enc["primary"]))
        for k in range(3):
            lines.append(f'  <circle cx="{224.0 + k * 6.0:.1f}" cy="481.0" r="1.8" fill="{muted}"/>')
        lines.append(txt(137.0, 518.0, "Input embeddings", size=17.2, weight="600", fill=muted, anchor="middle", font=ff))
        lines.append("  </g>")

        # ---- 3. Column 2: Encoder Stack x N (x = 282..594, y = 144..690, inline + -> LayerNorm!) ----
        enc_x, enc_y, enc_w, enc_h = 282.0, 144.0, 312.0, 546.0
        enc_n = int(self.spec.get("encoder_layers", 6))
        sb_x, sb_w = enc_x + 18.0, 248.0
        sb_cx = sb_x + sb_w / 2.0  # 424.0
        res_x = enc_x + enc_w - 22.0  # 572.0 (crisp dedicated right residual channel)

        lines.append('  <g id="encoder-stack">')
        lines.append(txt(enc_x + enc_w / 2.0, 134.0, f"Encoder stack  × {enc_n}", size=21.5, weight="700", fill=enc["deep"], anchor="middle", font=ff))
        lines.append(f'  <rect x="{enc_x:.1f}" y="{enc_y:.1f}" width="{enc_w:.1f}" height="{enc_h:.1f}" rx="14.0" fill="#FFFFFF" stroke="{enc["primary"]}" stroke-width="2.1"/>')

        # Entry wire from Input embeddings -> up cleanly along x=264 -> tap at (sb_cx, 166) -> Self-attention top
        lines.append(
            wire_ortho(
                [(242.0, 481.0), (264.0, 481.0), (264.0, 166.0), (sb_cx, 166.0), (sb_cx, 188.0)],
                color=enc["primary"], marker="arr-enc", width=2.0, radius=7.0,
            )
        )
        lines.append(f'  <circle cx="{sb_cx:.1f}" cy="166.0" r="3.3" fill="{ink}"/>')

        # 3a. Self-attention (y = 192..318, h = 126)
        sa_y, sa_h = 192.0, 126.0
        lines.append(f'  <rect x="{sb_x:.1f}" y="{sa_y:.1f}" width="{sb_w:.1f}" height="{sa_h:.1f}" rx="10.0" fill="{enc["soft"]}" stroke="{enc["border"]}" stroke-width="1.5"/>')
        lines.append(txt(sb_cx, sa_y + 24.0, "Self-attention", size=19.0, weight="700", fill=enc["deep"], anchor="middle", font=ff))
        lines.append(
            glyph_attention_matrix(
                sb_x + 14.0, sa_y + 34.0, 88.0, 84.0,
                color=enc["primary"], weights=self.spec["self_attention_weights"], shades=enc["shades"],
            )
        )
        lines.append(
            glyph_qkv_projection(
                sb_x + 114.0, sa_y + 35.0, 122.0, 82.0,
                color=enc["primary"], labels=("Q", "K", "V"),
                colors=[enc["mid"], "#D4E4F5", enc["mid"]], ink=ink, font=ff, font_size=17.5,
            )
        )

        # Inline Residual Add (+) at y = 342 -> LayerNorm 1 (y = 368..398)
        e_add1_y = 342.0
        n1_y, n1_h = 368.0, 30.0
        lines.append(wire_line(sb_cx, sa_y + sa_h, sb_cx, e_add1_y - 13.0, color=enc["primary"], marker="arr-enc", width=1.9))
        lines.append(wire_ortho([(sb_cx, 166.0), (res_x, 166.0), (res_x, e_add1_y), (sb_cx + 14.0, e_add1_y)], color=ink, marker="arr-ink", width=1.6, radius=7.0))
        lines.append(_plus_circle(sb_cx, e_add1_y, r=11.5, stroke=ink, fill="#FFFFFF"))
        lines.append(wire_line(sb_cx, e_add1_y + 11.5, sb_cx, n1_y - 3.0, color=ink, marker="arr-ink", width=1.8))
        lines.append(f'  <rect x="{sb_x + 34.0:.1f}" y="{n1_y:.1f}" width="{sb_w - 68.0:.1f}" height="{n1_h:.1f}" rx="6.0" fill="{nrm["soft"]}" stroke="{nrm["border"]}" stroke-width="1.4"/>')
        lines.append(txt(sb_cx, n1_y + 21.0, "LayerNorm", size=17.5, weight="700", fill=nrm["deep"], anchor="middle", font=ff))

        # Connector down to Feed-forward (with residual tap at y = 418)
        lines.append(wire_line(sb_cx, n1_y + n1_h, sb_cx, 434.0, color=ink, marker="arr-ink", width=1.9))
        lines.append(f'  <circle cx="{sb_cx:.1f}" cy="418.0" r="3.3" fill="{ink}"/>')

        # 3b. Feed-forward (y = 438..564, h = 126)
        ff_y, ff_h = 438.0, 126.0
        lines.append(f'  <rect x="{sb_x:.1f}" y="{ff_y:.1f}" width="{sb_w:.1f}" height="{ff_h:.1f}" rx="10.0" fill="{enc["soft"]}" stroke="{enc["border"]}" stroke-width="1.5"/>')
        lines.append(txt(sb_cx, ff_y + 24.0, "Feed-forward", size=19.0, weight="700", fill=enc["deep"], anchor="middle", font=ff))
        lines.append(txt(sb_cx, ff_y + 45.0, "(position-wise MLP)", size=17.2, weight="400", fill=muted, anchor="middle", font=ff))
        lines.append(glyph_mlp_network(sb_x + 48.0, ff_y + 54.0, 152.0, 64.0, color=enc["primary"], node_fill=enc["mid"], layers=(3, 4, 3)))

        # Inline Residual Add (+) at y = 588 -> LayerNorm 2 (y = 614..644)
        e_add2_y = 588.0
        n2_y, n2_h = 614.0, 30.0
        lines.append(wire_line(sb_cx, ff_y + ff_h, sb_cx, e_add2_y - 13.0, color=ink, marker="arr-ink", width=1.9))
        lines.append(wire_ortho([(sb_cx, 418.0), (res_x, 418.0), (res_x, e_add2_y), (sb_cx + 14.0, e_add2_y)], color=ink, marker="arr-ink", width=1.6, radius=7.0))
        lines.append(_plus_circle(sb_cx, e_add2_y, r=11.5, stroke=ink, fill="#FFFFFF"))
        lines.append(wire_line(sb_cx, e_add2_y + 11.5, sb_cx, n2_y - 3.0, color=ink, marker="arr-ink", width=1.8))
        lines.append(f'  <rect x="{sb_x + 34.0:.1f}" y="{n2_y:.1f}" width="{sb_w - 68.0:.1f}" height="{n2_h:.1f}" rx="6.0" fill="{nrm["soft"]}" stroke="{nrm["border"]}" stroke-width="1.4"/>')
        lines.append(txt(sb_cx, n2_y + 21.0, "LayerNorm", size=17.5, weight="700", fill=nrm["deep"], anchor="middle", font=ff))
        lines.append("  </g>")

        # ---- 4. Column 3: Encoder Memory (x = 634..732, y = 248..620) ----
        mem_x, mem_y, mem_w, mem_h = 634.0, 248.0, 98.0, 372.0
        mem_cx = mem_x + mem_w / 2.0
        lines.append('  <g id="encoder-memory">')
        lines.append(txt(mem_cx, 206.0, "Encoder memory", size=18.5, weight="700", fill=ink, anchor="middle", font=ff))
        lines.append(txt(mem_cx, 228.0, "(K, V states)", size=17.2, weight="400", fill=muted, anchor="middle", font=ff))
        lines.append(f'  <rect x="{mem_x:.1f}" y="{mem_y:.1f}" width="{mem_w:.1f}" height="{mem_h:.1f}" rx="10.0" fill="#F8FAFC" stroke="{p["frame_border"]}" stroke-width="1.4"/>')
        lines.append(glyph_embedding_memory(mem_x + 4.0, mem_y + 8.0, mem_w - 8.0, mem_h - 16.0, color=enc["primary"], rows=6, dims=5))
        lines.append("  </g>")

        # Clean ZERO-overlap exit from Encoder LayerNorm 2 bottom -> right along y=668 -> up along x=612 -> Encoder memory left
        lines.append(
            wire_ortho(
                [(sb_cx, n2_y + n2_h), (sb_cx, 668.0), (612.0, 668.0), (612.0, 434.0), (mem_x - 3.0, 434.0)],
                color=ink, marker="arr-ink", width=2.0, radius=7.0,
            )
        )

        # ---- 5. Column 4: Decoder Stack x N (x = 782..1158, y = 144..690, BOTTOM-TO-TOP with inline + -> LayerNorm!) ----
        dec_x, dec_y, dec_w, dec_h = 782.0, 144.0, 376.0, 546.0
        dec_n = int(self.spec.get("decoder_layers", 6))
        dsb_x, dsb_w = dec_x + 18.0, 312.0
        dsb_cx = dsb_x + dsb_w / 2.0  # 956.0
        dres_x = dec_x + dec_w - 22.0  # 1136.0 (crisp dedicated right residual channel!)

        lines.append('  <g id="decoder-stack">')
        lines.append(txt(dec_x + dec_w / 2.0, 134.0, f"Decoder stack  × {dec_n}", size=21.5, weight="700", fill=dec["deep"], anchor="middle", font=ff))
        lines.append(f'  <rect x="{dec_x:.1f}" y="{dec_y:.1f}" width="{dec_w:.1f}" height="{dec_h:.1f}" rx="14.0" fill="#FFFFFF" stroke="{dec["primary"]}" stroke-width="2.1"/>')

        # 5a. Bottom Sub-block: Masked self-attention (y = 582..674, h = 92) -> (+) at y=560 -> LayerNorm 1 (y=512..540)
        msa_y, msa_h = 582.0, 92.0
        lines.append(f'  <rect x="{dsb_x:.1f}" y="{msa_y:.1f}" width="{dsb_w:.1f}" height="{msa_h:.1f}" rx="10.0" fill="{dec["soft"]}" stroke="{dec["border"]}" stroke-width="1.5"/>')
        lines.append(txt(dsb_cx, msa_y + 22.0, "Masked self-attention", size=18.5, weight="700", fill=dec["deep"], anchor="middle", font=ff))
        lines.append(
            glyph_causal_attention(
                dsb_x + 22.0, msa_y + 26.0, 68.0, 60.0,
                color=dec["primary"], weights=self.spec["masked_self_attention_weights"], shades=dec["shades"],
            )
        )
        lines.append(
            glyph_qkv_projection(
                dsb_x + 126.0, msa_y + 26.0, 156.0, 62.0,
                color=dec["primary"], labels=("Q", "K", "V"),
                colors=[dec["mid"], "#E6DCF4", dec["mid"]], ink=ink, font=ff, font_size=17.4,
            )
        )

        d_add1_y = 561.0
        dn1_y, dn1_h = 512.0, 28.0
        lines.append(wire_line(dsb_cx, msa_y, dsb_cx, d_add1_y + 13.0, color=dec["primary"], marker="arr-dec", width=1.9))
        lines.append(f'  <circle cx="{dsb_cx:.1f}" cy="682.0" r="3.2" fill="{ink}"/>')
        lines.append(wire_ortho([(dsb_cx, 682.0), (dres_x, 682.0), (dres_x, d_add1_y), (dsb_cx + 14.0, d_add1_y)], color=ink, marker="arr-ink", width=1.6, radius=7.0))
        lines.append(_plus_circle(dsb_cx, d_add1_y, r=11.0, stroke=ink, fill="#FFFFFF"))
        lines.append(wire_line(dsb_cx, d_add1_y - 11.0, dsb_cx, dn1_y + dn1_h + 3.0, color=ink, marker="arr-ink", width=1.8))
        lines.append(f'  <rect x="{dsb_x + 56.0:.1f}" y="{dn1_y:.1f}" width="{dsb_w - 112.0:.1f}" height="{dn1_h:.1f}" rx="6.0" fill="{nrm["soft"]}" stroke="{nrm["border"]}" stroke-width="1.4"/>')
        lines.append(txt(dsb_cx, dn1_y + 20.0, "LayerNorm", size=17.4, weight="700", fill=nrm["deep"], anchor="middle", font=ff))

        # 5b. Middle Sub-block: Cross-attention (y = 392..494, h = 102) -> (+) at y=371 -> LayerNorm 2 (y=322..350)
        ca_y, ca_h = 392.0, 102.0
        lines.append(f'  <rect x="{dsb_x:.1f}" y="{ca_y:.1f}" width="{dsb_w:.1f}" height="{ca_h:.1f}" rx="10.0" fill="{crs["soft"]}" stroke="{crs["border"]}" stroke-width="1.5"/>')
        lines.append(txt(dsb_cx, ca_y + 22.0, "Cross-attention", size=18.5, weight="700", fill=crs["deep"], anchor="middle", font=ff))

        # K & V boxes (left side) with crisp orange bus underneath — ZERO text crossed!
        kv_y = ca_y + 46.0
        k_cx, v_cx = dsb_x + 28.0, dsb_x + 68.0
        lines.append(txt(k_cx, kv_y - 5.0, "K", size=17.4, weight="700", fill=crs["deep"], anchor="middle", font=ff))
        lines.append(f'  <rect x="{k_cx - 13.0:.1f}" y="{kv_y:.1f}" width="26.0" height="22.0" rx="3.5" fill="{crs["mid"]}" stroke="{crs["primary"]}" stroke-width="1.3"/>')
        lines.append(txt(v_cx, kv_y - 5.0, "V", size=17.4, weight="700", fill=crs["deep"], anchor="middle", font=ff))
        lines.append(f'  <rect x="{v_cx - 13.0:.1f}" y="{kv_y:.1f}" width="26.0" height="22.0" rx="3.5" fill="{crs["mid"]}" stroke="{crs["primary"]}" stroke-width="1.3"/>')

        # Cross-attention heatmap (center, 3x6)
        lines.append(
            glyph_cross_attention(
                dsb_x + 98.0, ca_y + 32.0, 128.0, 62.0,
                color=crs["primary"], weights=self.spec["cross_attention_weights"], shades=crs["shades"],
            )
        )

        # Q box (right side, wired directly from Decoder LayerNorm 1 — ZERO text crossed!)
        q_cx = dsb_x + 268.0
        lines.append(txt(q_cx, kv_y - 5.0, "Q", size=17.4, weight="700", fill=dec["deep"], anchor="middle", font=ff))
        lines.append(f'  <rect x="{q_cx - 13.0:.1f}" y="{kv_y:.1f}" width="26.0" height="22.0" rx="3.5" fill="{dec["mid"]}" stroke="{dec["primary"]}" stroke-width="1.3"/>')

        # Decoder LayerNorm 1 -> Residual 2 tap (y=503) + purple elbow directly into Q box bottom!
        lines.append(wire_ortho([(dsb_cx, dn1_y), (dsb_cx, 503.0), (q_cx, 503.0), (q_cx, kv_y + 24.0)], color=dec["primary"], marker="arr-dec", width=1.9, radius=5.0))
        lines.append(f'  <circle cx="{dsb_cx:.1f}" cy="503.0" r="3.2" fill="{ink}"/>')

        # Orange Cross-attention K & V bus from Encoder memory right -> cleanly into K & V bottoms
        mem_out_x = mem_x + mem_w
        bus_y = kv_y + 36.0
        lines.append(
            wire_ortho(
                [(mem_out_x, 446.0), (758.0, 446.0), (758.0, bus_y), (k_cx, bus_y), (k_cx, kv_y + 24.0)],
                color=crs["primary"], marker="arr-crs", width=2.2, radius=5.0,
            )
        )
        lines.append(
            wire_ortho(
                [(k_cx, bus_y), (v_cx, bus_y), (v_cx, kv_y + 24.0)],
                color=crs["primary"], marker="arr-crs", width=2.1, radius=5.0,
            )
        )
        lines.append(f'  <circle cx="{k_cx:.1f}" cy="{bus_y:.1f}" r="2.8" fill="{crs["primary"]}"/>')

        d_add2_y = 371.0
        dn2_y, dn2_h = 322.0, 28.0
        lines.append(wire_line(dsb_cx, ca_y, dsb_cx, d_add2_y + 13.0, color=crs["primary"], marker="arr-crs", width=1.9))
        lines.append(wire_ortho([(dsb_cx, 503.0), (dres_x, 503.0), (dres_x, d_add2_y), (dsb_cx + 14.0, d_add2_y)], color=ink, marker="arr-ink", width=1.6, radius=7.0))
        lines.append(_plus_circle(dsb_cx, d_add2_y, r=11.0, stroke=ink, fill="#FFFFFF"))
        lines.append(wire_line(dsb_cx, d_add2_y - 11.0, dsb_cx, dn2_y + dn2_h + 3.0, color=ink, marker="arr-ink", width=1.8))
        lines.append(f'  <rect x="{dsb_x + 56.0:.1f}" y="{dn2_y:.1f}" width="{dsb_w - 112.0:.1f}" height="{dn2_h:.1f}" rx="6.0" fill="{nrm["soft"]}" stroke="{nrm["border"]}" stroke-width="1.4"/>')
        lines.append(txt(dsb_cx, dn2_y + 20.0, "LayerNorm", size=17.4, weight="700", fill=nrm["deep"], anchor="middle", font=ff))

        # 5c. Top Sub-block: Feed-forward (MLP) (y = 228..302, h = 74) -> (+) at y=207 -> LayerNorm 3 (y=158..186)
        dff_y, dff_h = 228.0, 74.0
        lines.append(wire_line(dsb_cx, dn2_y, dsb_cx, dff_y + dff_h + 3.0, color=ink, marker="arr-ink", width=1.9))
        lines.append(f'  <circle cx="{dsb_cx:.1f}" cy="312.0" r="3.2" fill="{ink}"/>')

        lines.append(f'  <rect x="{dsb_x:.1f}" y="{dff_y:.1f}" width="{dsb_w:.1f}" height="{dff_h:.1f}" rx="10.0" fill="{dec["soft"]}" stroke="{dec["border"]}" stroke-width="1.5"/>')
        lines.append(txt(dsb_x + 96.0, dff_y + 30.0, "Feed-forward", size=18.5, weight="700", fill=dec["deep"], anchor="middle", font=ff))
        lines.append(txt(dsb_x + 96.0, dff_y + 53.0, "(position-wise MLP)", size=17.2, weight="400", fill=muted, anchor="middle", font=ff))
        lines.append(glyph_mlp_network(dsb_x + 202.0, dff_y + 8.0, 96.0, 58.0, color=dec["primary"], node_fill=dec["mid"], layers=(3, 4, 3)))

        d_add3_y = 207.0
        dn3_y, dn3_h = 158.0, 28.0
        dn3_cy = dn3_y + dn3_h / 2.0
        lines.append(wire_line(dsb_cx, dff_y, dsb_cx, d_add3_y + 13.0, color=ink, marker="arr-ink", width=1.9))
        lines.append(wire_ortho([(dsb_cx, 312.0), (dres_x, 312.0), (dres_x, d_add3_y), (dsb_cx + 14.0, d_add3_y)], color=ink, marker="arr-ink", width=1.6, radius=7.0))
        lines.append(_plus_circle(dsb_cx, d_add3_y, r=11.0, stroke=ink, fill="#FFFFFF"))
        lines.append(wire_line(dsb_cx, d_add3_y - 11.0, dsb_cx, dn3_y + dn3_h + 3.0, color=ink, marker="arr-ink", width=1.8))
        lines.append(f'  <rect x="{dsb_x + 56.0:.1f}" y="{dn3_y:.1f}" width="{dsb_w - 112.0:.1f}" height="{dn3_h:.1f}" rx="6.0" fill="{nrm["soft"]}" stroke="{nrm["border"]}" stroke-width="1.4"/>')
        lines.append(txt(dsb_cx, dn3_y + 20.0, "LayerNorm", size=17.4, weight="700", fill=nrm["deep"], anchor="middle", font=ff))
        lines.append("  </g>")

        # ---- 6. Target Prefix + Positional Encoding (below Decoder, y = 706..832) ----
        tgt_toks = list(ex.get("target_prefix", ["<bos>", "je", "vois", "le"]))
        tgt_label = str(ex.get("target_label", "Target prefix (FR, shifted)"))
        tadd_cx, tadd_cy = dsb_cx, 722.0  # Aligned straight beneath Decoder centerline!
        tgt_rows = 2 if len(tgt_toks) > 2 else 1
        tgt_box_h = 62.0 if tgt_rows == 2 else 42.0

        lines.append('  <g id="target-pipeline">')
        # Straight vertical arrow from Target + -> Decoder Masked Self-attention
        lines.append(wire_line(tadd_cx, tadd_cy - 14.0, tadd_cx, msa_y + msa_h + 3.0, color=dec["primary"], marker="arr-dec", width=2.0))
        lines.append(_plus_circle(tadd_cx, tadd_cy, r=13.0, stroke=ink, fill="#FFFFFF"))

        # Sequential clean target path: Target tokens pill box -> UP into embedded vector strip -> RIGHT into + (left port)!
        lines.append(
            _token_pills_box(
                744.0, 752.0, 192.0, tgt_box_h, tgt_toks,
                border=dec["border"], fill=dec["soft"],
                pill_fill="#FFFFFF", pill_border=dec["border"],
                ink=ink, font=ff, font_size=17.2, rows=tgt_rows,
            )
        )
        lines.append(wire_line(840.0, 752.0, 840.0, 738.0, color=ink, marker="arr-ink", width=1.7))
        lines.append(_vec_strip(790.0, 710.0, 100.0, 24.0, [dec["shades"][4], dec["shades"][2], dec["shades"][3], dec["shades"][1]], dec["primary"]))
        lines.append(wire_line(890.0, tadd_cy, tadd_cx - 16.0, tadd_cy, color=ink, marker="arr-ink", width=1.8))
        lines.append(txt(840.0, 752.0 + tgt_box_h + 19.0, tgt_label, size=17.2, weight="600", fill=muted, anchor="middle", font=ff))

        # Target Positional encoding box on right of + -> arrow left into + (right port)
        lines.append(f'  <rect x="1024.0" y="706.0" width="134.0" height="90.0" rx="9.0" fill="{dec["soft"]}" stroke="{dec["border"]}" stroke-width="1.4"/>')
        lines.append(txt(1091.0, 729.0, "Positional", size=17.2, weight="700", fill=dec["deep"], anchor="middle", font=ff))
        lines.append(txt(1091.0, 749.0, "encoding", size=17.2, weight="700", fill=dec["deep"], anchor="middle", font=ff))
        lines.append(glyph_position_encoding(1032.0, 756.0, 118.0, 34.0, color=dec["primary"]))
        lines.append(wire_line(1024.0, tadd_cy, tadd_cx + 16.0, tadd_cy, color=ink, marker="arr-ink", width=1.8))
        lines.append("  </g>")

        # ---- 7. Column 5: Linear + Softmax -> Next-Token Probabilities (x = 1196..1412) ----
        dist = self.spec["output_distribution"]
        out_tokens = list(dist["tokens"])
        out_probs = [float(v) for v in dist["probabilities"]]
        last_tgt = tgt_toks[-1] if tgt_toks else "prefix"
        next_caption = str(ex.get("next_token_caption") or f"(next token after {last_tgt})")

        lines.append('  <g id="output-head">')
        lines.append(wire_line(dsb_x + dsb_w - 56.0, dn3_cy, 1196.0, dn3_cy, color=ink, marker="arr-ink", width=2.0))
        lines.append(f'  <rect x="1200.0" y="142.0" width="212.0" height="60.0" rx="10.0" fill="{io["soft"]}" stroke="{io["border"]}" stroke-width="1.6"/>')
        lines.append(txt(1306.0, 169.0, "Linear", size=19.0, weight="700", fill=io["deep"], anchor="middle", font=ff))
        lines.append(txt(1306.0, 191.0, "+ Softmax", size=19.0, weight="700", fill=io["deep"], anchor="middle", font=ff))

        lines.append(wire_line(1306.0, 202.0, 1306.0, 240.0, color=ink, marker="arr-ink", width=1.9))
        lines.append(glyph_probability_bars(1214.0, 244.0, 184.0, 78.0, color=io["primary"], soft_fill=io["mid"], probabilities=out_probs))

        lines.append(txt(1306.0, 348.0, "Output probabilities", size=18.5, weight="700", fill=ink, anchor="middle", font=ff))
        lines.append(txt(1306.0, 370.0, next_caption, size=17.2, weight="400", fill=muted, anchor="middle", font=ff))

        lines.append(
            glyph_probability_table(
                1202.0, 386.0, 208.0, 224.0,
                color=io["primary"], tokens=out_tokens, probabilities=out_probs,
                ink=ink, border=p["frame_border"], font=ff, font_size=17.4,
            )
        )
        if ex.get("synthetic"):
            disc = str(ex.get("disclosure", "Illustrative values"))
            lines.append(txt(1306.0, 636.0, disc, size=17.2, weight="400", fill=muted, anchor="middle", font=ff))
        lines.append("  </g>")

        # ---- 8. Bottom Key Contribution Comparison Strip (y = 856..996) ----
        if show_comp:
            comp = self.spec.get("comparison", {})
            c_head = str(comp.get("heading", "Key Contribution: Replace Recurrence with Attention"))
            rnn_t = str(comp.get("rnn_title", "RNN (sequential)"))
            rnn_c = str(comp.get("rnn_caption", "Step-by-step state · hard to parallelize"))
            tr_t = str(comp.get("transformer_title", "Transformer (parallel)"))
            tr_c = str(comp.get("transformer_caption", "All positions attend in parallel during training"))
            bullets = list(
                comp.get(
                    "bullets",
                    [
                        "O(1) path between any two positions",
                        "Direct long-range context modeling",
                        "Parallelizable training across tokens",
                    ],
                )
            )
            lines.append('  <g id="comparison-strip">')
            lines.append(txt(W / 2.0, 864.0, c_head, size=20.0, weight="700", fill=ink, anchor="middle", font=ff))
            lines.append(f'  <rect x="28.0" y="874.0" width="1384.0" height="120.0" rx="11.0" fill="{p["frame_bg"]}" stroke="{p["frame_border"]}" stroke-width="1.4"/>')

            lines.append(txt(244.0, 899.0, rnn_t, size=18.5, weight="700", fill=enc["deep"], anchor="middle", font=ff))
            lines.append(glyph_recurrent_chain(64.0, 906.0, 360.0, 56.0, color=neu["border"], fill=neu["fill"], arrow_color=ink, n=5))
            lines.append(txt(244.0, 982.0, rnn_c, size=17.2, weight="400", fill=enc["primary"], anchor="middle", font=ff))

            lines.append(f'  <line x1="464.0" y1="886.0" x2="464.0" y2="980.0" stroke="{p["line"]}" stroke-width="1.3" stroke-dasharray="5,4"/>')

            lines.append(txt(714.0, 899.0, tr_t, size=18.5, weight="700", fill=enc["deep"], anchor="middle", font=ff))
            lines.append(glyph_parallel_attention(506.0, 904.0, 416.0, 60.0, color=enc["primary"], fill=enc["mid"], n=6))
            lines.append(txt(714.0, 982.0, tr_c, size=17.2, weight="400", fill=enc["primary"], anchor="middle", font=ff))

            lines.append(f'  <line x1="964.0" y1="886.0" x2="964.0" y2="980.0" stroke="{p["line"]}" stroke-width="1.3" stroke-dasharray="5,4"/>')

            lines.append(f'  <rect x="980.0" y="884.0" width="418.0" height="98.0" rx="8.0" fill="#FFFFFF" stroke="{p["line"]}" stroke-width="1.2"/>')
            for idx, btext in enumerate(bullets[:3]):
                by = 895.0 + idx * 30.0
                lines.append(_check_badge(994.0, by, size=18.0, bg=io["primary"]))
                lines.append(txt(1022.0, by + 14.5, str(btext), size=17.2, weight="600", fill=ink, anchor="start", font=ff))
            lines.append("  </g>")

        lines.append("</svg>")
        return "\n".join(lines) + "\n"

    def _build_mechanism_flow_svg(self) -> str:
        """Build step-by-step live-computed Scaled Dot-Product Self-Attention explainer."""
        p = self.pal
        enc = p["encoder"]
        dec = p["decoder"]
        crs = p["cross"]
        io = p["io"]
        nrm = p["norm"]
        ink = p["ink"]
        muted = p["muted"]
        ff = self.font_sans

        tokens = list(self.spec["tokens"])
        causal = bool(self.spec.get("causal_mask", False))
        calc = compute_scaled_dot_product_attention(self.spec["Q"], self.spec["K"], self.spec["V"], causal_mask=causal)
        scores = calc["scores"]
        weights = calc["weights"]
        d_k = calc["d_k"]

        W, H = 1440.0, 820.0
        extra_markers = {"arr-enc": enc["primary"], "arr-crs": crs["primary"], "arr-ink": ink}
        lines = svg_open(
            W,
            H,
            bg=p["canvas"],
            title=self.spec.get("title", "Scaled Dot-Product Self-Attention"),
            desc="Pure-vector step-by-step attention computation explainer generated by FigCraft 2.1",
            extra_markers=extra_markers,
            slug="explainer-attention",
        )

        # Header
        lines.append('  <g id="hero-title">')
        lines.append(txt(W / 2.0, 52.0, str(self.spec.get("title", "Scaled Dot-Product Self-Attention")), size=36.0, weight="700", fill=ink, anchor="middle", font=ff))
        if self.spec.get("subtitle"):
            lines.append(txt(W / 2.0, 84.0, str(self.spec["subtitle"]), size=18.5, weight="400", fill=muted, anchor="middle", font=ff))
        lines.append("  </g>")

        def _step_badge(cx: float, cy: float, num: int, col: str) -> str:
            return "\n".join(
                [
                    f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="14.5" fill="{col}"/>',
                    txt(cx, cy + 6.0, str(num), size=17.5, weight="700", fill="#FFFFFF", anchor="middle", font=ff),
                ]
            )

        # Step 1: Tokens + Q/K/V Projections (x = 28..352, y = 128..616)
        lines.append('  <g id="step1-qkv">')
        lines.append(_step_badge(48.0, 146.0, 1, enc["primary"]))
        lines.append(txt(72.0, 152.0, "Project tokens to Q, K, V", size=19.5, weight="700", fill=ink, anchor="start", font=ff))

        # Input token column (dynamic vertical packing for 2..5 tokens)
        n = len(tokens)
        tok_x, tok_w = 34.0, 108.0
        tok_gap = 12.0 if n >= 5 else 16.0
        tok_h = min(58.0, (318.0 - (n - 1) * tok_gap) / max(1, n))
        tok_block_h = n * tok_h + (n - 1) * tok_gap
        tok_y0 = 376.0 - tok_block_h / 2.0
        for i, tok in enumerate(tokens):
            ty = tok_y0 + i * (tok_h + tok_gap)
            lines.append(f'  <rect x="{tok_x:.1f}" y="{ty:.1f}" width="{tok_w:.1f}" height="{tok_h:.1f}" rx="8.0" fill="#FFFFFF" stroke="{enc["border"]}" stroke-width="1.5"/>')
            lines.append(txt(tok_x + tok_w / 2.0, ty + tok_h * 0.63, tok, size=18.5, weight="700", fill=ink, anchor="middle", font=ff))

        # Q, K, V boxes
        proj_cfg = [
            ("Query  Q", "asks", io["soft"], io["border"], io["deep"], 190.0),
            ("Key  K", "answers", nrm["soft"], nrm["border"], nrm["deep"], 330.0),
            ("Value  V", "content", dec["soft"], dec["border"], dec["deep"], 470.0),
        ]
        px, pw, ph = 188.0, 160.0, 108.0
        mid_tok_y = 376.0
        for name, role, bg, brd, fg, py in proj_cfg:
            lines.append(f'  <rect x="{px:.1f}" y="{py:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="10.0" fill="{bg}" stroke="{brd}" stroke-width="1.6"/>')
            lines.append(txt(px + pw / 2.0, py + 42.0, name, size=20.0, weight="700", fill=fg, anchor="middle", font=ff))
            lines.append(txt(px + pw / 2.0, py + 72.0, f"({role})", size=17.4, weight="400", fill=muted, anchor="middle", font=ff))
            lines.append(wire_ortho([(tok_x + tok_w, mid_tok_y), (164.0, mid_tok_y), (164.0, py + ph / 2.0), (px - 3.0, py + ph / 2.0)], color=ink, marker="arr-ink", width=1.8, radius=6.0))
        lines.append("  </g>")

        # Dynamic matrix sizing so n in [2..5] ALWAYS keeps non-inverted, clean-clearance arrows!
        max_grid = 272.0
        cell = min(68.0, max_grid / n)
        grid_s = n * cell
        gy1 = 240.0 + (max_grid - grid_s) / 2.0
        gx1 = 466.0 + (max_grid - grid_s) / 2.0
        gx2 = 852.0 + (max_grid - grid_s) / 2.0
        gy2 = gy1

        # Step 2: Scaled Score Matrix Q K^T / sqrt(d_k)
        lines.append('  <g id="step2-scores">')
        lines.append(_step_badge(424.0, 146.0, 2, crs["primary"]))
        lines.append(txt(448.0, 152.0, f"Score & scale (d = {d_k})", size=19.5, weight="700", fill=ink, anchor="start", font=ff))
        lines.append(txt(gx1 + grid_s / 2.0, 192.0, "S = QKᵀ / √dₖ", size=20.5, weight="700", fill=crs["deep"], anchor="middle", font=self.font_math))

        smax = max((abs(v) for row in scores for v in row), default=1.0) or 1.0
        for c, tok in enumerate(tokens):
            lines.append(txt(gx1 + (c + 0.5) * cell, gy1 - 12.0, tok, size=17.4, weight="700", fill=muted, anchor="middle", font=ff))
        for r, tok in enumerate(tokens):
            lines.append(txt(gx1 - 12.0, gy1 + (r + 0.5) * cell + 6.0, tok, size=17.4, weight="700", fill=muted, anchor="end", font=ff))
            for c in range(n):
                val = scores[r][c]
                ratio = max(0.0, min(1.0, val / smax))
                shade = crs["shades"][min(len(crs["shades"]) - 1, int(round(ratio * (len(crs["shades"]) - 1))))]
                lines.append(f'  <rect x="{gx1+c*cell:.1f}" y="{gy1+r*cell:.1f}" width="{cell:.1f}" height="{cell:.1f}" fill="{shade}" stroke="#FFFFFF" stroke-width="1.2"/>')
                tcol = "#FFFFFF" if ratio > 0.78 else ink
                lines.append(txt(gx1 + (c + 0.5) * cell, gy1 + (r + 0.5) * cell + 6.0, f"{val:.2f}", size=17.2, weight="600", fill=tcol, anchor="middle", font=ff))
        lines.append(f'  <rect x="{gx1:.1f}" y="{gy1:.1f}" width="{grid_s:.1f}" height="{grid_s:.1f}" fill="none" stroke="{crs["primary"]}" stroke-width="1.6"/>')

        # Arrows from Q and K into Step 2 (strictly forward & clear of row labels!)
        arr_in_x = max(390.0, gx1 - 72.0)
        lines.append(wire_ortho([(px + pw, 244.0), (374.0, 244.0), (374.0, gy1 + grid_s * 0.28), (arr_in_x, gy1 + grid_s * 0.28)], color=ink, marker="arr-ink", width=1.8, radius=6.0))
        lines.append(wire_ortho([(px + pw, 384.0), (374.0, 384.0), (374.0, gy1 + grid_s * 0.72), (arr_in_x, gy1 + grid_s * 0.72)], color=ink, marker="arr-ink", width=1.8, radius=6.0))
        lines.append("  </g>")

        # Step 3: Softmax Attention Weights
        lines.append('  <g id="step3-softmax">')
        lines.append(_step_badge(818.0, 146.0, 3, enc["primary"]))
        lines.append(txt(842.0, 152.0, "Row-wise Softmax", size=19.5, weight="700", fill=ink, anchor="start", font=ff))
        lines.append(txt(gx2 + grid_s / 2.0, 192.0, "A = softmax(S)", size=20.5, weight="700", fill=enc["deep"], anchor="middle", font=self.font_math))

        wmax = max((max(row) for row in weights), default=1.0) or 1.0
        for c, tok in enumerate(tokens):
            lines.append(txt(gx2 + (c + 0.5) * cell, gy2 - 12.0, tok, size=17.4, weight="700", fill=muted, anchor="middle", font=ff))
        for r, tok in enumerate(tokens):
            lines.append(txt(gx2 - 12.0, gy2 + (r + 0.5) * cell + 6.0, tok, size=17.4, weight="700", fill=muted, anchor="end", font=ff))
            for c in range(n):
                wval = weights[r][c]
                ratio = max(0.0, min(1.0, wval / wmax))
                shade = enc["shades"][min(len(enc["shades"]) - 1, int(round(ratio * (len(enc["shades"]) - 1))))]
                lines.append(f'  <rect x="{gx2+c*cell:.1f}" y="{gy2+r*cell:.1f}" width="{cell:.1f}" height="{cell:.1f}" fill="{shade}" stroke="#FFFFFF" stroke-width="1.2"/>')
                tcol = "#FFFFFF" if ratio > 0.72 else ink
                lines.append(txt(gx2 + (c + 0.5) * cell, gy2 + (r + 0.5) * cell + 6.0, f"{wval:.2f}", size=17.2, weight="700" if ratio > 0.55 else "400", fill=tcol, anchor="middle", font=ff))
        lines.append(f'  <rect x="{gx2:.1f}" y="{gy2:.1f}" width="{grid_s:.1f}" height="{grid_s:.1f}" fill="none" stroke="{enc["primary"]}" stroke-width="1.6"/>')
        lines.append(txt(gx2 + grid_s / 2.0, gy2 + grid_s + 30.0, "Each row sums to 1.00 (darker = higher weight)", size=17.2, weight="400", fill=enc["primary"], anchor="middle", font=ff))

        # Forward arrow from Step 2 right edge to Step 3 left margin (guaranteed positive length!)
        lines.append(wire_line(gx1 + grid_s + 8.0, gy1 + grid_s / 2.0, gx2 - 68.0, gy2 + grid_s / 2.0, color=enc["primary"], marker="arr-enc", width=2.2))
        lines.append("  </g>")

        # Step 4: Live-Computed Context Output Z = A V (data-driven shades & exact numeric cells!)
        z_out = calc["output"]
        d_v = len(z_out[0])
        z_max = max(1.0, max((abs(v) for row in z_out for v in row), default=0.0))
        z_box_x, z_box_w = 1178.0, 234.0
        lines.append('  <g id="step4-output">')
        lines.append(_step_badge(1194.0, 146.0, 4, dec["primary"]))
        lines.append(txt(1218.0, 152.0, "Weighted sum", size=19.5, weight="700", fill=ink, anchor="start", font=ff))
        lines.append(txt(z_box_x + z_box_w / 2.0, 192.0, "Z = A V", size=20.5, weight="700", fill=dec["deep"], anchor="middle", font=self.font_math))

        lines.append(f'  <rect x="{z_box_x:.1f}" y="{gy1:.1f}" width="{z_box_w:.1f}" height="{grid_s:.1f}" rx="10.0" fill="{dec["soft"]}" stroke="{dec["border"]}" stroke-width="1.6"/>')
        vec_x0 = z_box_x + 88.0
        vec_w = z_box_w - 98.0
        cw_z = vec_w / max(1, d_v)
        bar_h = min(34.0, cell - 14.0)
        for r, tok in enumerate(tokens):
            ry = gy1 + r * cell + (cell - bar_h) / 2.0
            lines.append(txt(z_box_x + 12.0, ry + bar_h * 0.68, f"z({tok})", size=17.2, weight="700", fill=dec["deep"], anchor="start", font=ff))
            for c_idx, zval in enumerate(z_out[r]):
                ratio = max(0.0, min(1.0, abs(float(zval)) / z_max))
                s_idx = 0 if abs(float(zval)) < 1e-9 else min(len(dec["shades"]) - 1, max(1, int(round(ratio * (len(dec["shades"]) - 1)))))
                cx_z = vec_x0 + c_idx * cw_z
                lines.append(f'  <rect x="{cx_z:.1f}" y="{ry:.1f}" width="{cw_z:.1f}" height="{bar_h:.1f}" fill="{dec["shades"][s_idx]}" stroke="#FFFFFF" stroke-width="0.9"/>')
                z_txt_col = "#FFFFFF" if s_idx >= 3 else ink
                z_fmt = f"{zval:.1f}" if d_v >= 4 else f"{zval:.2f}"
                lines.append(txt(cx_z + cw_z / 2.0, ry + bar_h * 0.68, z_fmt, size=17.2, weight="600", fill=z_txt_col, anchor="middle", font=ff))
            lines.append(f'  <rect x="{vec_x0:.1f}" y="{ry:.1f}" width="{vec_w:.1f}" height="{bar_h:.1f}" rx="2.0" fill="none" stroke="{dec["primary"]}" stroke-width="1.1"/>')

        lines.append(wire_line(gx2 + grid_s + 8.0, gy2 + grid_s / 2.0, z_box_x - 4.0, gy1 + grid_s / 2.0, color=enc["primary"], marker="arr-enc", width=2.2))
        lines.append(
            wire_ortho(
                [(px + pw, 524.0), (372.0, 524.0), (372.0, 592.0), (z_box_x + z_box_w / 2.0, 592.0), (z_box_x + z_box_w / 2.0, gy1 + grid_s + 4.0)],
                color=ink, marker="arr-ink", width=1.8, radius=8.0,
            )
        )
        lines.append(txt(838.0, 583.0, "Value vectors V flow directly into weighted aggregation", size=17.2, weight="600", fill=muted, anchor="middle", font=ff))
        lines.append("  </g>")

        # Bottom summary chain ("Putting it together")
        dash = "7,5" if self.theme == "sketchnote" else ""
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        lines.append('  <g id="summary-chain">')
        lines.append(f'  <rect x="28.0" y="644.0" width="1384.0" height="106.0" rx="11.0" fill="{p["frame_bg"]}" stroke="{p["frame_border"]}" stroke-width="1.5"{dash_attr}/>')
        chain = [
            ("Q", "asks", io["soft"], io["border"], io["deep"]),
            ("K", "answers", nrm["soft"], nrm["border"], nrm["deep"]),
            ("QKᵀ", "compare", crs["soft"], crs["border"], crs["deep"]),
            ("÷ √dₖ", "scale", crs["soft"], crs["border"], crs["deep"]),
            ("Softmax", "weights", enc["soft"], enc["border"], enc["deep"]),
            ("V", "values", dec["soft"], dec["border"], dec["deep"]),
            ("Z", "context", dec["soft"], dec["border"], dec["deep"]),
        ]
        cw, ch, cgap = 154.0, 68.0, 42.0
        cx0 = (W - (len(chain) * cw + (len(chain) - 1) * cgap)) / 2.0
        cy0 = 663.0
        for idx, (top_l, sub_l, bg, brd, fg) in enumerate(chain):
            bx = cx0 + idx * (cw + cgap)
            lines.append(f'  <rect x="{bx:.1f}" y="{cy0:.1f}" width="{cw:.1f}" height="{ch:.1f}" rx="8.0" fill="{bg}" stroke="{brd}" stroke-width="1.4"/>')
            top_font = self.font_math if any(ch in top_l for ch in ("ᵀ", "ₖ", "√", "÷")) else ff
            lines.append(txt(bx + cw / 2.0, cy0 + 28.0, top_l, size=18.8, weight="700", fill=fg, anchor="middle", font=top_font))
            lines.append(txt(bx + cw / 2.0, cy0 + 52.0, sub_l, size=17.2, weight="400", fill=muted, anchor="middle", font=ff))
            if idx < len(chain) - 1:
                lines.append(wire_line(bx + cw + 4.0, cy0 + ch / 2.0, bx + cw + cgap - 4.0, cy0 + ch / 2.0, color=ink, marker="arr-ink", width=1.8))

        if self.spec.get("takeaway"):
            lines.append(txt(W / 2.0, 790.0, str(self.spec["takeaway"]), size=19.0, weight="700", fill=enc["deep"], anchor="middle", font=ff))
        lines.append("  </g>")

        lines.append("</svg>")
        return "\n".join(lines) + "\n"

    def export(
        self,
        out_base: Path,
        *,
        png_scale: float = 2.0,
        dpi: int | None = None,
        browser_pages: bool = False,
    ) -> dict[str, Any]:
        out_base = Path(out_base)
        out_base.parent.mkdir(parents=True, exist_ok=True)
        svg_path = out_base.with_suffix(".svg")
        pdf_path = out_base.with_suffix(".pdf")
        png_path = out_base.with_suffix(".png")
        manifest_path = out_base.with_suffix(".manifest.json")

        svg_text = self.build_svg()
        svg_path.write_text(svg_text, encoding="utf-8", newline="\n")

        topo = self.validate_topology()
        lint = export_and_lint.lint_svg(
            svg_text,
            width_mm=self.width_mm,
            strict_pure_vector=True,
            strict_font_floor=self.strict_font_floor,
        )
        exp = export_and_lint.export_svg_files(
            svg_path,
            pdf_path=pdf_path,
            png_path=png_path,
            scale=png_scale,
            width_mm=self.width_mm,
            dpi=dpi,
        )
        bpages = export_and_lint.write_browser_export_pages(svg_path, out_base.parent) if browser_pages else []
        manifest = {
            "engine": "FigCraft 2.1 ExplainerFigure",
            "layout": self.layout,
            "theme": self.theme,
            "width_mm": self.width_mm,
            "topology": topo,
            "lint": lint,
            "export": exp,
            "browser_pages": bpages,
            "visual_review": "pending",
        }
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="FigCraft 2.1 Pure-Vector Editorial Mechanism Explainer CLI")
    ap.add_argument("--spec", type=Path, help="Input explainer JSON spec")
    ap.add_argument("--out", type=Path, required=True, help="Output base path (without extension)")
    ap.add_argument("--layout", choices=["encoder-decoder", "mechanism-flow"], default="encoder-decoder", help="Demo layout when using --self-test")
    ap.add_argument("--theme", choices=["editorial", "sketchnote"], default=None, help="Override explainer theme")
    ap.add_argument("--scale", type=float, default=2.0, help="PNG preview scale (default 2.0)")
    ap.add_argument("--dpi", type=int, default=None, help="Optional print DPI")
    ap.add_argument("--self-test", action="store_true", help="Render built-in demo spec")
    args = ap.parse_args()

    if args.self_test:
        spec = demo_transformer_spec() if args.layout == "encoder-decoder" else demo_attention_mechanism_spec(args.theme or "sketchnote")
    elif args.spec:
        spec = json.loads(args.spec.read_text(encoding="utf-8-sig"))
    else:
        ap.error("Provide --spec <file.json> or --self-test")

    if args.theme:
        spec["theme"] = args.theme

    fig = ExplainerFigure.from_spec(spec)
    manifest = fig.export(args.out, png_scale=args.scale, dpi=args.dpi)
    print(
        f"[DONE] {args.out.name}: layout={fig.layout} theme={fig.theme} "
        f"topo_ok={manifest['topology']['ok']} lint_ok={manifest['lint']['ok']} "
        f"min_pt={manifest['lint']['min_print_font_pt']:.2f}"
    )
    return 0 if (manifest["topology"]["ok"] and manifest["lint"]["ok"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
