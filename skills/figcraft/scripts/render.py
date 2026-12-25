#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FigCraft 2.0 · Publication Scientific Data Plot Renderer (20 Chart Types).

Upgrades over v1:
  - 4 publication palettes: morandi (default), nature, okabe-ito, grayscale
  - Pure-vector confusion & correlation heatmaps (zero unnecessary raster <image> in SVG/PDF)
  - --title-mode auto|none|figure|panel|all (zero redundant top banner on paper figures by default)
  - Pre-write canonical JSON / NaN validation (never leaves orphan images without manifest)
  - Grayscale violin hatch differentiation + isolated matplotlib.rc_context()
  - Honest pure_vector / hybrid_vector reporting + resolved font diagnostics
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform
from statistics import NormalDist
import sys
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.text import Text
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

SKILL = SCRIPTS_DIR.parent
from core.style_presets import data_palette_names, get_data_palette  # noqa: E402
from core.typography import check_cjk_support, mpl_font_stack  # noqa: E402

TYPES = (
    "histogram box violin ecdf errorbar confidence-band regression residual qq "
    "bland-altman forest roc precision-recall calibration confusion correlation "
    "contour surface spectrogram multi-panel"
).split()

LINESTYLES = ("-", "--", "-.", ":")
MARKERS = ("o", "s", "^", "D")
HATCHES = ("", "///", "xxx", "...")


def vector(data: dict[str, Any], key: str, minimum: int = 1) -> np.ndarray:
    value = np.asarray(data[key], dtype=float)
    if value.ndim != 1 or value.size < minimum or not np.isfinite(value).all():
        raise ValueError(f"{key}: require >= {minimum} finite numbers in a one-dimensional array")
    return value


def paired(data: dict[str, Any], *keys: str, minimum: int = 1) -> list[np.ndarray]:
    arrays = [vector(data, key, minimum) for key in keys]
    if len({a.size for a in arrays}) != 1:
        raise ValueError(f"{keys}: lengths must match")
    return arrays


def bounds(data: dict[str, Any], center: str = "y") -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    y, low, high = paired(data, center, "lower", "upper")
    if np.any(low > y) or np.any(y > high):
        raise ValueError("Require lower <= estimate <= upper")
    if not data.get("interval_label"):
        raise ValueError("interval_label must declare CI, SD, SE or another interval meaning")
    return y, low, high


def binary_curve(data: dict[str, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    truth, score = paired(data, "y_true", "score", minimum=2)
    if set(truth) != {0.0, 1.0}:
        raise ValueError("Binary curves require both classes encoded as 0 and 1")
    order = np.argsort(-score, kind="stable")
    truth, score = truth[order], score[order]
    ends = np.r_[np.flatnonzero(np.diff(score)), len(score) - 1]
    tp = np.r_[0.0, np.cumsum(truth)[ends]]
    fp = np.r_[0.0, np.cumsum(1.0 - truth)[ends]]
    recall, fpr = tp / truth.sum(), fp / (1.0 - truth).sum()
    precision = np.divide(tp, tp + fp, out=np.ones_like(tp), where=(tp + fp) > 0)
    return fpr, recall, precision, float(truth.mean())


def _build_rc(palette_cfg: dict[str, Any], fonts: list[str]) -> dict[str, Any]:
    return {
        "font.family": fonts,
        "font.size": 8.0,
        "axes.titlesize": 8.8,
        "axes.titleweight": "bold",
        "axes.labelsize": 8.0,
        "axes.edgecolor": palette_cfg["ink"],
        "axes.labelcolor": palette_cfg["ink"],
        "xtick.color": palette_cfg["ink"],
        "ytick.color": palette_cfg["ink"],
        "xtick.labelsize": 7.4,
        "ytick.labelsize": 7.4,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "legend.fontsize": 7.0,
        "legend.frameon": False,
        "axes.linewidth": 0.8,
        "lines.linewidth": 1.45,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": False,
        "grid.color": palette_cfg["grid"],
        "grid.linewidth": 0.55,
        "grid.alpha": 0.75,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "axes.unicode_minus": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    }


def _draw_vector_matrix(
    ax,
    matrix: np.ndarray,
    labels: list[str],
    *,
    cmap_name: str,
    vmin: float,
    vmax: float,
    fmt: str,
    cbar_label: str,
    ink: str,
    vector_cells: bool = True,
) -> None:
    cmap = plt.get_cmap(cmap_name)
    norm = matplotlib.colors.Normalize(vmin=vmin, vmax=vmax)
    n_rows, n_cols = matrix.shape
    if vector_cells:
        # Pure-vector rectangle cells -> zero embedded <image> in SVG/PDF!
        for i in range(n_rows):
            for j in range(n_cols):
                rgba = cmap(norm(matrix[i, j]))
                ax.add_patch(
                    Rectangle((j - 0.5, i - 0.5), 1.0, 1.0, facecolor=rgba, edgecolor="white", linewidth=0.8)
                )
        ax.set_xlim(-0.5, n_cols - 0.5)
        ax.set_ylim(n_rows - 0.5, -0.5)
        ax.set_aspect("equal")
        mappable = matplotlib.cm.ScalarMappable(norm=norm, cmap=cmap)
        mappable.set_array(matrix)
    else:
        mappable = ax.imshow(matrix, cmap=cmap, norm=norm)

    ax.set_xticks(range(n_cols), labels, rotation=32, ha="right")
    ax.set_yticks(range(n_rows), labels)
    for spine in ("top", "right", "left", "bottom"):
        ax.spines[spine].set_visible(True)
        ax.spines[spine].set_linewidth(0.6)
        ax.spines[spine].set_color(ink)
    for i in range(n_rows):
        for j in range(n_cols):
            val = matrix[i, j]
            rgba = cmap(norm(val))
            lum = 0.2126 * rgba[0] + 0.7152 * rgba[1] + 0.0722 * rgba[2]
            ax.text(
                j,
                i,
                fmt.format(val),
                ha="center",
                va="center",
                fontsize=7.2,
                fontweight="bold",
                color="white" if lum < 0.48 else ink,
            )
    cbar = ax.figure.colorbar(mappable, ax=ax, label=cbar_label, shrink=0.82, pad=0.03)
    if vector_cells and getattr(cbar, "solids", None) is not None:
        cbar.solids.set_rasterized(False)
        cbar.solids.set_edgecolor("face")


def draw(ax, kind: str, data: dict[str, Any], pal: dict[str, Any], vector_heatmap: bool = True) -> None:
    colors = pal["series"]
    gray = pal["grayscale"]
    ink = colors[0]
    ref_col = pal["reference"]

    if kind == "histogram":
        ax.hist(
            vector(data, "values"),
            bins=data.get("bins", 15),
            color=colors[0],
            alpha=0.82,
            edgecolor="white",
            linewidth=0.65,
        )
        ax.grid(axis="y", linestyle="-", alpha=0.55)
        ax.set_axisbelow(True)
        ax.set(xlabel="Value", ylabel="Count")

    elif kind in ("box", "violin", "ecdf"):
        groups = data["groups"]
        if not groups:
            raise ValueError("groups cannot be empty")
        values = [vector(g, "values", 2 if kind == "violin" else 1) for g in groups]
        labels = [g["label"] for g in groups]
        if kind == "box":
            bp = ax.boxplot(
                values,
                tick_labels=labels,
                patch_artist=True,
                widths=0.52,
                medianprops={"color": pal["ink"], "linewidth": 1.3},
                whiskerprops={"color": pal["muted"], "linewidth": 0.9},
                capprops={"color": pal["muted"], "linewidth": 0.9},
                flierprops={"markeredgecolor": pal["muted"], "markersize": 3.5},
            )
            for i, box in enumerate(bp["boxes"]):
                box.set(
                    facecolor=colors[i % len(colors)],
                    edgecolor=pal["ink"],
                    linewidth=0.8,
                    alpha=0.68,
                    hatch=HATCHES[i % 4] if gray else "",
                )
            ax.grid(axis="y", alpha=0.5)
            ax.set_axisbelow(True)
            ax.set_ylabel("Value")
        elif kind == "violin":
            if any(np.ptp(v) == 0 for v in values):
                raise ValueError("Violin density requires variation within each group; use box or ECDF for constant groups")
            vp = ax.violinplot(values, showmeans=False, showmedians=True)
            for key in ("cbars", "cmins", "cmaxes", "cmedians"):
                vp[key].set_color(pal["ink"])
                vp[key].set_linewidth(1.0)
            for i, body in enumerate(vp["bodies"]):
                body.set(
                    facecolor=colors[i % len(colors)],
                    edgecolor=pal["ink"],
                    linewidth=0.8,
                    alpha=0.62,
                )
                if gray:
                    body.set_hatch(HATCHES[i % 4])
            ax.set_xticks(range(1, len(labels) + 1), labels)
            ax.grid(axis="y", alpha=0.5)
            ax.set_axisbelow(True)
            ax.set_ylabel("Value")
        else:
            for i, (v, label) in enumerate(zip(values, labels)):
                ax.step(
                    np.sort(v),
                    np.arange(1, len(v) + 1) / len(v),
                    where="post",
                    label=label,
                    color=colors[i % len(colors)],
                    linestyle=LINESTYLES[i % 4],
                    linewidth=1.5,
                )
            ax.grid(True, alpha=0.45)
            ax.set_axisbelow(True)
            ax.set(xlabel="Value", ylabel="Cumulative probability", ylim=(0, 1.03))
            ax.legend(frameon=False)

    elif kind in ("errorbar", "confidence-band"):
        x = vector(data, "x")
        y, low, high = bounds(data)
        if len(x) != len(y):
            raise ValueError("x and intervals must have equal lengths")
        if kind == "errorbar":
            ax.errorbar(
                x, y, yerr=[y - low, high - y], fmt="o", markersize=4.2,
                capsize=3.0, elinewidth=1.1, color=ink, label=data["interval_label"],
            )
        else:
            order = np.argsort(x)
            x, y, low, high = [v[order] for v in (x, y, low, high)]
            ax.plot(x, y, color=ink, linewidth=1.6)
            ax.fill_between(x, low, high, color=ink, alpha=0.20, label=data["interval_label"])
        ax.grid(True, alpha=0.45)
        ax.set_axisbelow(True)
        ax.set(xlabel="X", ylabel="Estimate")
        ax.legend(frameon=False)

    elif kind == "regression":
        x, y = paired(data, "x", "y", minimum=3)
        if np.ptp(x) == 0:
            raise ValueError("Regression requires varying x")
        coefficients = np.polyfit(x, y, 1)
        grid = np.linspace(x.min(), x.max(), 100)
        ax.scatter(x, y, s=16, color=ink, alpha=0.72, edgecolors="white", linewidths=0.35)
        ax.plot(grid, np.polyval(coefficients, grid), color=colors[1], linewidth=1.6, label="OLS fit")
        ax.grid(True, alpha=0.45)
        ax.set_axisbelow(True)
        ax.set(xlabel="X", ylabel="Y")
        ax.legend(frameon=False)

    elif kind == "residual":
        fitted, residual = paired(data, "fitted", "residuals")
        ax.scatter(fitted, residual, s=16, color=ink, alpha=0.72, edgecolors="white", linewidths=0.35)
        ax.axhline(0, color=colors[1], ls="--", linewidth=1.1)
        ax.grid(True, alpha=0.45)
        ax.set_axisbelow(True)
        ax.set(xlabel="Fitted value", ylabel="Residual")

    elif kind == "qq":
        values = np.sort(vector(data, "values", minimum=2))
        theoretical = np.array([NormalDist().inv_cdf(float(p)) for p in (np.arange(len(values)) + 0.5) / len(values)])
        ax.scatter(theoretical, values, s=15, color=ink, alpha=0.75)
        qx = np.array([NormalDist().inv_cdf(0.25), NormalDist().inv_cdf(0.75)])
        slope = np.diff(np.quantile(values, [0.25, 0.75]))[0] / np.diff(qx)[0]
        intercept = np.quantile(values, 0.25) - slope * qx[0]
        ax.plot(theoretical, intercept + slope * theoretical, color=colors[1], ls="--", linewidth=1.2, label="Quartile reference")
        ax.grid(True, alpha=0.45)
        ax.set_axisbelow(True)
        ax.set(xlabel="Theoretical normal quantile", ylabel="Sample quantile")

    elif kind == "bland-altman":
        a, b = paired(data, "a", "b", minimum=2)
        difference, mean = a - b, (a + b) / 2.0
        bias, sd = difference.mean(), difference.std(ddof=1)
        ax.scatter(mean, difference, s=15, color=ink, alpha=0.72)
        for value, label, ls, col in [
            (bias, "Mean diff", "-", colors[1]),
            (bias - 1.96 * sd, "Lower LoA", "--", ref_col),
            (bias + 1.96 * sd, "Upper LoA", ":", ref_col),
        ]:
            ax.axhline(value, color=col, ls=ls, linewidth=1.1, label=f"{label}: {value:.3g}")
        ax.grid(True, alpha=0.4)
        ax.set_axisbelow(True)
        ax.set(xlabel="Mean of paired measurements", ylabel="Difference (A - B)")
        ax.legend(frameon=False, fontsize=6.4, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3)

    elif kind == "forest":
        y, low, high = bounds(data, "effect")
        labels = data["labels"]
        if len(labels) != len(y):
            raise ValueError("labels and effects must have equal lengths")
        null = float(data.get("null", 0))
        scale = data.get("xscale", "linear")
        if scale not in ("linear", "log") or (scale == "log" and (np.any(low <= 0) or null <= 0)):
            raise ValueError("Log effect plots require positive bounds and a positive null (usually 1)")
        positions = np.arange(len(y))
        ax.errorbar(y, positions, xerr=[y - low, high - y], fmt="s", markersize=4.5, color=ink, capsize=3, label=data["interval_label"])
        ax.axvline(null, color=colors[1], ls="--", linewidth=1.1)
        ax.set_yticks(positions, labels)
        ax.set(xlabel="Effect estimate", xscale=scale)
        ax.invert_yaxis()
        ax.grid(axis="x", alpha=0.45)
        ax.set_axisbelow(True)
        ax.legend(frameon=False, fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, -0.22))

    elif kind in ("roc", "precision-recall"):
        series_list = data.get("series")
        if series_list:
            for i, item in enumerate(series_list):
                fpr, recall, precision, prevalence = binary_curve(item)
                col = colors[i % len(colors)]
                ls = LINESTYLES[i % 4] if gray else "-"
                lw = 1.8 if i == 0 else 1.3
                if kind == "roc":
                    auc = float(np.trapezoid(recall, fpr))
                    ax.plot(fpr, recall, color=col, ls=ls, lw=lw, label=f"{item['label']} (AUC={auc:.3f})")
                else:
                    ap = float(np.sum(np.diff(recall) * precision[1:]))
                    ax.step(recall, precision, where="pre", color=col, ls=ls, lw=lw, label=f"{item['label']} (AP={ap:.3f})")
            if kind == "roc":
                ax.plot([0, 1], [0, 1], color=ref_col, ls="--", lw=1.0, label="Chance")
                ax.set(xlabel="False positive rate", ylabel="True positive rate")
            else:
                ax.axhline(prevalence, color=ref_col, ls="--", lw=1.0, label=f"Prevalence={prevalence:.2f}")
                ax.set(xlabel="Recall", ylabel="Precision")
        else:
            fpr, recall, precision, prevalence = binary_curve(data)
            if kind == "roc":
                auc = float(np.trapezoid(recall, fpr))
                ax.plot(fpr, recall, color=ink, lw=1.7, label=f"AUC = {auc:.3f}")
                ax.fill_between(fpr, 0, recall, color=ink, alpha=0.08)
                ax.plot([0, 1], [0, 1], color=ref_col, ls="--", lw=1.0, label="Chance")
                ax.set(xlabel="False positive rate", ylabel="True positive rate")
            else:
                ap = float(np.sum(np.diff(recall) * precision[1:]))
                ax.step(recall, precision, where="pre", color=ink, lw=1.7, label=f"AP = {ap:.3f}")
                ax.axhline(prevalence, color=ref_col, ls="--", lw=1.0, label=f"Prevalence = {prevalence:.3f}")
                ax.set(xlabel="Recall", ylabel="Precision")
        ax.grid(True, alpha=0.45)
        ax.set_axisbelow(True)
        ax.set(xlim=(0, 1), ylim=(0, 1.03))
        if kind == "precision-recall":
            ax.legend(frameon=True, facecolor="white", edgecolor="none", framealpha=0.88, loc="lower left")
        else:
            ax.legend(frameon=False, loc="lower right")

    elif kind == "calibration":
        series_list = data.get("series")
        bins = data.get("bins", 10)
        if not isinstance(bins, int) or bins < 1:
            raise ValueError("bins must be a positive integer")
        if series_list:
            for i, item in enumerate(series_list):
                truth, p = paired(item, "y_true", "probability")
                if not set(truth).issubset({0.0, 1.0}) or np.any((p < 0) | (p > 1)):
                    raise ValueError("Calibration requires binary truth and probabilities in [0,1]")
                indices = np.minimum((p * bins).astype(int), bins - 1)
                pairs = [(p[indices == k].mean(), truth[indices == k].mean()) for k in range(bins) if np.any(indices == k)]
                ax.plot(
                    *np.array(pairs).T,
                    marker=MARKERS[i % 4],
                    markersize=4.0,
                    ls=LINESTYLES[i % 4] if gray else "-",
                    lw=1.6 if i == 0 else 1.25,
                    color=colors[i % len(colors)],
                    label=item["label"],
                )
        else:
            truth, p = paired(data, "y_true", "probability")
            if not set(truth).issubset({0.0, 1.0}) or np.any((p < 0) | (p > 1)):
                raise ValueError("Calibration requires binary truth and probabilities in [0,1]")
            indices = np.minimum((p * bins).astype(int), bins - 1)
            pairs = [(p[indices == k].mean(), truth[indices == k].mean()) for k in range(bins) if np.any(indices == k)]
            ax.plot(*np.array(pairs).T, "o-", markersize=4.2, lw=1.6, color=ink, label="Observed bins")
        ax.plot([0, 1], [0, 1], ls="--", lw=1.0, color=ref_col, label="Ideal")
        ax.grid(True, alpha=0.45)
        ax.set_axisbelow(True)
        ax.set(xlabel="Mean predicted probability", ylabel="Observed positive fraction", xlim=(0, 1), ylim=(0, 1.02))
        ax.legend(frameon=False, loc="upper left")

    elif kind in ("confusion", "correlation"):
        matrix = np.asarray(data["matrix"], dtype=float)
        labels = data["labels"]
        if matrix.ndim != 2 or not np.isfinite(matrix).all() or not labels:
            raise ValueError("matrix must be finite and two-dimensional; labels cannot be empty")
        if kind == "confusion":
            if matrix.shape != (len(labels), len(labels)) or np.any(matrix < 0) or np.any(matrix != np.floor(matrix)):
                raise ValueError("Confusion matrix must be square nonnegative integer counts")
            normalize = bool(data.get("normalize", False))
            if normalize:
                totals = matrix.sum(axis=1, keepdims=True)
                if np.any(totals == 0):
                    raise ValueError("Cannot normalize a true class with zero observations")
                matrix = matrix / totals
            _draw_vector_matrix(
                ax,
                matrix,
                labels,
                cmap_name=pal["seq_cmap"],
                vmin=0.0,
                vmax=1.0 if normalize else float(matrix.max() or 1.0),
                fmt="{:.2f}" if normalize else "{:.0f}",
                cbar_label="Row fraction" if normalize else "Count",
                ink=pal["ink"],
                vector_cells=vector_heatmap,
            )
            ax.set(xlabel="Predicted class", ylabel="True class")
        else:
            if matrix.shape[1] != len(labels) or matrix.shape[0] < 2 or np.any(matrix.std(axis=0) == 0):
                raise ValueError("Correlation needs >=2 rows, one label per column and no constant columns")
            corr = np.atleast_2d(np.corrcoef(matrix, rowvar=False))
            _draw_vector_matrix(
                ax,
                corr,
                labels,
                cmap_name=pal["div_cmap"],
                vmin=-1.0,
                vmax=1.0,
                fmt="{:.2f}",
                cbar_label="Pearson r",
                ink=pal["ink"],
                vector_cells=vector_heatmap,
            )

    elif kind in ("contour", "surface"):
        x, y = vector(data, "x", 2), vector(data, "y", 2)
        z = np.asarray(data["z"], dtype=float)
        if z.shape != (len(y), len(x)) or not np.isfinite(z).all() or np.any(np.diff(x) <= 0) or np.any(np.diff(y) <= 0):
            raise ValueError("z shape must be (len(y),len(x)); grid coordinates must increase strictly")
        xx, yy = np.meshgrid(x, y)
        cmap = pal["field_cmap"]
        if kind == "contour":
            image = ax.contourf(xx, yy, z, levels=data.get("levels", 12), cmap=cmap)
        else:
            image = ax.plot_surface(xx, yy, z, cmap=cmap, linewidth=0, antialiased=True)
            ax.set_zlabel(data.get("zlabel", "Value"))
        ax.figure.colorbar(image, ax=ax, label=data.get("zlabel", "Value"), shrink=0.72)
        ax.set(xlabel="X", ylabel="Y")

    elif kind == "spectrogram":
        signal = vector(data, "signal", minimum=4)
        rate = float(data["sample_rate"])
        nfft = data.get("nfft", min(128, len(signal)))
        overlap = data.get("overlap", nfft // 2)
        if not np.isfinite(rate) or rate <= 0 or not isinstance(nfft, int) or not 2 <= nfft <= len(signal) or not isinstance(overlap, int) or not 0 <= overlap < nfft:
            raise ValueError("Require sample_rate > 0, integer 2 <= nfft <= signal length and 0 <= overlap < nfft")
        _, _, _, image = ax.specgram(signal, NFFT=nfft, Fs=rate, noverlap=overlap, cmap=pal["field_cmap"])
        ax.set(xlabel="Time (s)", ylabel="Frequency (Hz)")
        ax.figure.colorbar(image, ax=ax, label="Power spectral density (dB/Hz)", shrink=0.8)

    else:
        raise ValueError(f"Unknown or nested panel type: {kind}")


def demo(kind: str) -> dict[str, Any]:
    rng = np.random.default_rng(20261013)
    values = rng.normal(0, 1, 100)
    groups = [{"label": label, "values": rng.normal(i * 0.6, 1, 60).tolist()} for i, label in enumerate(["A", "B", "C"])]
    x = np.linspace(0, 10, 30)
    y = 0.7 * x + rng.normal(0, 0.6, len(x))
    low, high = (0.7 * x - 0.6).tolist(), (0.7 * x + 0.6).tolist()
    truth = rng.integers(0, 2, 200)
    probability = np.clip(0.2 + 0.6 * truth + rng.normal(0, 0.18, len(truth)), 0.001, 0.999)
    grid = np.linspace(-2, 2, 30)
    xx, yy = np.meshgrid(grid, grid)
    cases = {
        "histogram": {"values": values.tolist(), "bins": 15},
        "box": {"groups": groups},
        "violin": {"groups": groups},
        "ecdf": {"groups": groups},
        "errorbar": {"x": x[::4].tolist(), "y": (0.7 * x[::4]).tolist(), "lower": low[::4], "upper": high[::4], "interval_label": "Synthetic interval (not an estimated CI)"},
        "confidence-band": {"x": x.tolist(), "y": (0.7 * x).tolist(), "lower": low, "upper": high, "interval_label": "Synthetic interval (not an estimated CI)"},
        "regression": {"x": x.tolist(), "y": y.tolist()},
        "residual": {"fitted": (0.7 * x).tolist(), "residuals": (y - 0.7 * x).tolist()},
        "qq": {"values": values.tolist()},
        "bland-altman": {"a": (10 + values).tolist(), "b": (10 + values + rng.normal(0.15, 0.3, len(values))).tolist()},
        "forest": {"labels": ["Study A", "Study B", "Study C"], "effect": [0.2, 0.5, 0.35], "lower": [-0.1, 0.2, 0.12], "upper": [0.5, 0.8, 0.58], "interval_label": "Synthetic interval (not an estimated CI)"},
        "roc": {"y_true": truth.tolist(), "score": probability.tolist()},
        "precision-recall": {"y_true": truth.tolist(), "score": probability.tolist()},
        "calibration": {"y_true": truth.tolist(), "probability": probability.tolist(), "bins": 8},
        "confusion": {"labels": ["Negative", "Positive"], "matrix": [[82, 18], [11, 89]]},
        "correlation": {"labels": ["A", "B", "C"], "matrix": np.column_stack([values, 0.6 * values + rng.normal(0, 0.5, len(values)), rng.normal(0, 1, len(values))]).tolist()},
        "contour": {"x": grid.tolist(), "y": grid.tolist(), "z": np.exp(-(xx**2) - yy**2).tolist()},
        "surface": {"x": grid.tolist(), "y": grid.tolist(), "z": np.exp(-(xx**2) - yy**2).tolist()},
        "spectrogram": {"signal": (np.sin(2 * np.pi * 15 * np.arange(1000) / 200) + 0.5 * np.sin(2 * np.pi * 40 * np.arange(1000) / 200) + rng.normal(0, 0.15, 1000)).tolist(), "sample_rate": 200, "nfft": 128},
    }
    cases["multi-panel"] = {
        "columns": 2,
        "panels": [
            {"type": t, "data": cases[t], "title": title}
            for t, title in [("histogram", "Distribution"), ("regression", "Relationship"), ("roc", "Discrimination"), ("calibration", "Calibration")]
        ],
    }
    return {
        "type": kind,
        "title": kind.replace("-", " ").title(),
        "data": cases[kind],
        "synthetic": True,
        "provenance": {"source": "Explicit synthetic demonstration; RNG seed 20261013", "note": "Do not use as experimental results"},
    }


def render(
    spec: dict[str, Any],
    out: Path | str,
    gray: bool | None = None,
    width_mm: float = 89.0,
    dpi: int = 600,
    *,
    palette: str | None = None,
    title_mode: str = "auto",
    vector_heatmap: bool = True,
) -> dict[str, Any]:
    kind = spec["type"]
    if kind not in TYPES:
        raise ValueError(f"Unsupported type {kind}")
    if not np.isfinite(width_mm) or width_mm <= 0 or dpi < 1:
        raise ValueError("width_mm and dpi must be positive")
    if not spec.get("synthetic") and not spec.get("provenance", {}).get("source"):
        raise ValueError("Real-data figures require provenance.source")
    if title_mode not in ("auto", "none", "figure", "panel", "all"):
        raise ValueError(f"Invalid title_mode {title_mode!r}")

    # Validate finite canonical JSON BEFORE writing any image files (prevents orphan files on NaN)
    canonical = json.dumps(spec, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")
    data_canonical = json.dumps(spec["data"], sort_keys=True, allow_nan=False).encode("utf-8")

    if palette is None:
        if gray is True:
            palette = "grayscale"
        elif gray is False:
            palette = "okabe-ito"
        else:
            palette = "morandi"
    pal = get_data_palette(palette)
    is_gray = pal["grayscale"]

    fonts = mpl_font_stack(include_cjk=True)
    text_pool = [spec.get("title", ""), spec.get("xlabel", ""), spec.get("ylabel", "")]
    if kind == "multi-panel":
        for p in spec["data"].get("panels", []):
            text_pool.extend([p.get("title", ""), p.get("xlabel", ""), p.get("ylabel", "")])
    cjk_ok, cjk_warns = check_cjk_support(text_pool)

    data = spec["data"]
    width = width_mm / 25.4

    with matplotlib.rc_context(_build_rc(pal, fonts)):
        if kind == "multi-panel":
            panels = data["panels"]
            cols = data.get("columns", 2)
            if not panels or not isinstance(cols, int) or not 1 <= cols <= len(panels):
                raise ValueError("Require nonempty panels and 1 <= columns <= panel count")
            rows = (len(panels) + cols - 1) // cols
            fig = plt.figure(figsize=(width, width * 0.72 * rows / cols), layout="constrained")
            show_fig_title = title_mode in ("figure", "all") and bool(spec.get("title"))
            show_panel_title = title_mode in ("auto", "panel", "all")
            if show_fig_title:
                fig.suptitle(spec["title"], fontsize=9.2, fontweight="bold")
            for i, p in enumerate(panels):
                ax = fig.add_subplot(rows, cols, i + 1, projection="3d" if p["type"] == "surface" else None)
                draw(ax, p["type"], p["data"], pal, vector_heatmap=vector_heatmap)
                if show_panel_title:
                    ax.set_title(f"({chr(97 + i)}) " + p.get("title", p["type"]), loc="left", pad=5)
                for key in ("xlabel", "ylabel"):
                    if key in p:
                        getattr(ax, "set_" + key)(p[key])
        else:
            fig = plt.figure(figsize=(width, width * 0.78), layout="constrained")
            ax = fig.add_subplot(111, projection="3d" if kind == "surface" else None)
            draw(ax, kind, data, pal, vector_heatmap=vector_heatmap)
            show_single_title = title_mode in ("figure", "panel", "all") and bool(spec.get("title"))
            if show_single_title:
                ax.set_title(spec.get("title", ""), loc="left", pad=5)
            for key in ("xlabel", "ylabel"):
                if key in spec:
                    getattr(ax, "set_" + key)(spec[key])

        if spec.get("synthetic"):
            fig.supxlabel("SYNTHETIC DEMO — NOT EXPERIMENTAL RESULTS", fontsize=6.0, color="#555555")

        fig.canvas.draw()
        outside: list[str] = []
        for text in fig.findobj(Text):
            if text.get_visible() and text.get_text() and text.get_clip_on() is False:
                box = text.get_window_extent(fig.canvas.get_renderer())
                if box.x0 < -1 or box.y0 < -1 or box.x1 > fig.bbox.width + 1 or box.y1 > fig.bbox.height + 1:
                    outside.append(text.get_text())

        out_p = Path(out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        files: list[str] = []
        for ext in ("svg", "pdf", "png"):
            target = out_p.with_suffix("." + ext)
            fig.savefig(target, dpi=dpi, facecolor="white")
            files.append(target.name)
        plt.close(fig)

    svg_text = out_p.with_suffix(".svg").read_text(encoding="utf-8")
    pure_vector = "<image" not in svg_text

    out_p.with_suffix(".json").write_text(
        json.dumps(spec, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    report = {
        "type": kind,
        "palette": palette,
        "title_mode": title_mode,
        "synthetic": bool(spec.get("synthetic")),
        "provenance": spec.get("provenance"),
        "spec_sha256": hashlib.sha256(canonical).hexdigest(),
        "data_sha256": hashlib.sha256(data_canonical).hexdigest(),
        "width_mm": width_mm,
        "dpi": dpi,
        "grayscale": is_gray,
        "pure_vector": pure_vector,
        "fonts_resolved": fonts,
        "cjk_warnings": cjk_warns if not cjk_ok else [],
        "python": platform.python_version(),
        "matplotlib": matplotlib.__version__,
        "numpy": np.__version__,
        "files": files,
        "text_outside_canvas": outside,
        "visual_review": "pending",
        "method": {
            "roc": "trapezoidal ROC AUC; ties grouped",
            "precision-recall": "AP = sum(delta recall * precision at threshold)",
            "bland-altman": "A-B; sample SD ddof=1; LoA=bias +/- 1.96 SD; assumption-dependent",
            "correlation": "Pearson correlation; complete finite rows only",
            "qq": "Normal quantiles (i+0.5)/n; quartile reference",
            "spectrogram": "Matplotlib specgram; default Hann window, PSD scaling",
            "calibration": "Equal-width probability bins; empty bins omitted",
            "regression": "Unweighted OLS line; no inferred uncertainty",
        }.get(kind, "Declared data; see references/data-plotting.md"),
    }
    out_p.with_suffix(".manifest.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, help="UTF-8 JSON with type, data and provenance.source")
    parser.add_argument("--demo", choices=TYPES + ["all"], help="Explicitly generate labeled synthetic examples")
    parser.add_argument("--list", action="store_true", help="List all 65 chart types from catalog.json")
    parser.add_argument("--out", type=Path, default=Path("figure-output"))
    parser.add_argument("--width-mm", type=float, help="Defaults: 89 mm single / 180 mm multi-panel")
    parser.add_argument("--dpi", type=int, default=600)
    parser.add_argument("--palette", choices=data_palette_names(), default=None, help="Publication palette (default: morandi)")
    parser.add_argument("--grayscale", action="store_true", help="Shortcut for --palette grayscale")
    parser.add_argument("--color", action="store_true", help="Legacy alias for --palette okabe-ito")
    parser.add_argument("--title-mode", choices=["auto", "none", "figure", "panel", "all"], default="auto")
    args = parser.parse_args()

    if args.list:
        catalog = SKILL / "assets/catalog.json"
        if catalog.exists():
            for row in json.loads(catalog.read_text(encoding="utf-8")):
                print(f"{row['id']:22} {row['route']:12} {row['name']}")
        else:
            print("\n".join(TYPES))
        return 0

    if bool(args.spec) == bool(args.demo):
        parser.error("Choose exactly one of --spec or --demo")

    palette = args.palette
    if palette is None:
        if args.grayscale:
            palette = "grayscale"
        elif args.color:
            palette = "okabe-ito"
        else:
            palette = "morandi"

    kinds = TYPES if args.demo == "all" else [args.demo]
    specs = [json.loads(args.spec.read_text(encoding="utf-8-sig"))] if args.spec else [demo(k) for k in kinds]
    for spec in specs:
        width = args.width_mm if args.width_mm is not None else (180.0 if spec["type"] == "multi-panel" else 89.0)
        report = render(
            spec,
            args.out / spec["type"],
            width_mm=width,
            dpi=args.dpi,
            palette=palette,
            title_mode=args.title_mode,
        )
        vec_tag = "pure-vector" if report["pure_vector"] else "hybrid-vector"
        print(
            f"{report['type']}: SVG/PDF/PNG saved ({palette}, {vec_tag}); "
            f"clipping candidates={len(report['text_outside_canvas'])}; visual review pending"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
