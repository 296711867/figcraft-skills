#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FigCraft 2.0 · Cross-Platform Offline 65-Type Gallery & Contact Sheet Builder.

Fixes v1 issues:
  - Zero hardcoded Windows font paths (uses core.typography.find_pil_font)
  - Adaptive contact-sheet grid (works for any plot count, not hardcoded 4x5)
  - Graceful fallback when demo PNGs have not been generated yet (optional --render-demos)
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import math
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageDraw

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

SKILL = SCRIPTS_DIR.parent
from core.typography import find_pil_font  # noqa: E402
import render as render_mod  # noqa: E402


def build_gallery(
    out_html: Path,
    *,
    renders_dir: Path | None = None,
    render_demos: bool = False,
    contact_sheet: Path | None = None,
    palette: str = "morandi",
) -> int:
    catalog = json.loads((SKILL / "assets/catalog.json").read_text(encoding="utf-8"))

    tmp_ctx = None
    if renders_dir is None:
        tmp_ctx = tempfile.TemporaryDirectory(prefix="figcraft-gallery-")
        renders_dir = Path(tmp_ctx.name)
        render_demos = True

    if render_demos:
        for kind in render_mod.TYPES:
            if not (renders_dir / f"{kind}.png").is_file():
                spec = render_mod.demo(kind)
                w_mm = 180.0 if kind == "multi-panel" else 89.0
                render_mod.render(spec, renders_dir / kind, width_mm=w_mm, dpi=220, palette=palette)

    cards: list[str] = []
    for row in catalog:
        title = f"{row['name']} · {row['id']}"
        route = row["route"]
        if route == "python":
            png = renders_dir / f"{row['id']}.png"
            if png.is_file():
                b64 = base64.b64encode(png.read_bytes()).decode("ascii")
                preview = f'<img loading="lazy" alt="{html.escape(title)} (synthetic demo)" src="data:image/png;base64,{b64}">'
            else:
                preview = '<p class="missing">运行 <code>python scripts/gallery.py --render-demos</code> 生成合成预览。</p>'
            badge = "Python 可直接渲染 · 合成示例"
            cmd = f"python scripts/render.py --spec examples/specs/{row['id']}.json --palette {palette} --out figure-output"
        else:
            preview = f'<p class="spec-note">布局规范：<code>{html.escape(row["reference"])}</code></p>'
            badge = "结构与通用图型规范（按规范绘制 SVG）"
            cmd = f"请使用 FigCraft 绘制 {row['name']}（{row['id']}），保留可编辑 SVG 并导出 PDF/PNG。"

        search = html.escape(" ".join(str(row.get(k, "")) for k in ("name", "english", "id", "use", "route")), quote=True)
        cards.append(
            f'<article data-search="{search}" data-route="{route}">'
            f'<h2>{html.escape(title)}</h2>'
            f'<p class="badge">{badge}</p>'
            f'<p class="desc">{html.escape(row.get("use", ""))}</p>'
            f'<div class="preview">{preview}</div>'
            f'<pre class="cmd">{html.escape(cmd)}</pre>'
            f"</article>"
        )

    page = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>FigCraft 2.0 · 65 类科研图型画廊</title>
<style>
body{{font:15px/1.6 system-ui,-apple-system,"Microsoft YaHei",sans-serif;color:#1e293b;background:#f8fafc;margin:0;padding:28px}}
main{{max-width:1380px;margin:auto}}
header{{margin-bottom:24px}}
h1{{margin:0 0 8px;font-size:24px}}
.controls{{display:flex;gap:12px;flex-wrap:wrap;margin:14px 0}}
input,select{{font:inherit;padding:9px 12px;border:1px solid #cbd5e1;border-radius:6px;background:#fff}}
input{{flex:1;min-width:260px}}
#grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:18px}}
article{{padding:18px;background:#fff;border:1px solid #e2e8f0;border-radius:8px;display:flex;flex-direction:column;gap:8px}}
h2{{font-size:16px;margin:0;color:#0f172a}}
.badge{{font-size:12px;color:#475569;margin:0}}
.desc{{font-size:13.5px;color:#334155;margin:0}}
.preview img{{width:100%;height:auto;border:1px solid #f1f5f9;border-radius:4px}}
.spec-note,.missing{{font-size:13px;color:#64748b;background:#f8fafc;padding:10px;border-radius:6px;margin:0}}
pre.cmd{{font:12px/1.45 Consolas,monospace;background:#f1f5f9;padding:8px 10px;border-radius:6px;overflow-x:auto;margin:auto 0 0}}
[hidden]{{display:none!important}}
</style></head><body><main>
<header><h1>FigCraft 2.0 · 65 类科研图型索引</h1>
<p>包含 45 类结构与通用图型布局规范，以及 20 类可直接运行的科研统计模板。统计预览采用合成数据，仅供查看版式。</p>
<div class="controls">
<input id="search" placeholder="搜索图型：架构、roc、forest、heatmap、sankey…">
<select id="route"><option value="">全部 65 类</option><option value="guided-svg">布局规范 · 45 类</option><option value="python">科研统计模板 · 20 类</option></select>
</div><p id="count"></p></header>
<section id="grid">{''.join(cards)}</section></main>
<script>
const s=document.querySelector('#search'),r=document.querySelector('#route'),cs=[...document.querySelectorAll('article')];
function f(){{const q=s.value.trim().toLowerCase();let n=0;for(const c of cs){{const ok=c.dataset.search.toLowerCase().includes(q)&&(!r.value||c.dataset.route===r.value);c.hidden=!ok;if(ok)n++;}}document.querySelector('#count').textContent=`当前显示 ${{n}} / ${{cs.length}} 类`;}}
s.addEventListener('input',f);r.addEventListener('change',f);f();
</script></body></html>"""

    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(page, encoding="utf-8")

    if contact_sheet:
        plots = [row for row in catalog if row["route"] == "python"]
        cols = 4
        rows = math.ceil(len(plots) / cols)
        cellw, cellh = 480, 420
        sheet = Image.new("RGB", (cellw * cols, cellh * rows), "white")
        draw = ImageDraw.Draw(sheet)
        font = find_pil_font(18, prefer_cjk=False)
        for i, row in enumerate(plots):
            x, y = (i % cols) * cellw, (i // cols) * cellh
            draw.text((x + 14, y + 10), row["id"], font=font, fill="#1E293B")
            png = renders_dir / f"{row['id']}.png"
            if png.is_file():
                with Image.open(png) as im:
                    im = im.convert("RGB")
                    im.thumbnail((cellw - 20, cellh - 48))
                    sheet.paste(im, (x + (cellw - im.width) // 2, y + 42))
        contact_sheet.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(contact_sheet)

    if tmp_ctx:
        tmp_ctx.cleanup()
    return len(catalog)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build offline searchable 65-type HTML gallery")
    ap.add_argument("--out", type=Path, default=Path("figure-output/gallery.html"))
    ap.add_argument("--renders-dir", type=Path, default=None, help="Existing demo PNG directory")
    ap.add_argument("--render-demos", action="store_true", help="Render synthetic previews into renders-dir if missing")
    ap.add_argument("--contact-sheet", type=Path, default=None, help="Optional contact-sheet PNG path")
    ap.add_argument("--palette", default="morandi", help="Palette for synthetic demo previews")
    args = ap.parse_args()

    n = build_gallery(
        args.out,
        renders_dir=args.renders_dir,
        render_demos=args.render_demos,
        contact_sheet=args.contact_sheet,
        palette=args.palette,
    )
    print(f"[OK] Offline gallery built: {args.out} ({n} chart types)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
