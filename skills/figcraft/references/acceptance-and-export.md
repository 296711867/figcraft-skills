# 统一导出、静态体检与视觉验收闭环（路线 E）

交付标准不是脚本不报错，而是机器检查无误且实际打开渲染图确认清晰准确。

## 一、一键静态体检与矢量导出

对所有 SVG 运行统一导出与 Linter：

```bash
python scripts/export_and_lint.py \
  --svg figure-output/fig1.svg \
  --width-mm 180 \
  --scale 2.5 \
  --json-out figure-output/fig1.lint.json
```

脚本一次完成：
- **12 项静态检查（`SVG001` 到 `SVG012`）**：有效 XML 与 `viewBox`、重复或断链 ID、CairoSVG 居中 `<tspan>` 错位坑、字体与原始 LaTeX 泄漏（`_{` / `^{` / `\alpha`）、外链字体或网络图片、元素越出画布边界、嵌入栅格 `<image>` 识别、CairoSVG 不兼容 `<filter>` 与 `<foreignObject>`，以及按 `--width-mm` 换算后的最小印刷字号检查（默认低于 6.0 pt 告警；加 `--strict-font-floor` 后任何可见文字低于 6.0 pt 直接报错）。
- **高清导出**：优先通过 `cairosvg` 输出矢量 `.pdf` 与 `.png`（传 `--scale 2.5` 生成清晰预览，正式投稿可传 `--width-mm 180 --dpi 600` 计算精确像素宽）。

### 浏览器兜底导出与防平铺检查

如果当前环境未安装 `cairosvg`，或绘制了含复杂 CSS 排版的 HTML 内联图：

1. 加 `--browser-pages` 生成精确尺寸的内联 HTML 页（`@1x.html`、`@2x.html`，高度超过 2160 px 时自动加 `@2x_top.html` 与 `@2x_bot.html`）。绝不用 `<img src="*.svg">`（渲染会丢失字形或样式）。
2. 用本地临时 HTTP 服务打开页面，把浏览器 viewport 设为精确内容宽高后执行**普通截屏（禁止 `fullPage: true`）**，高图上下分片截取后用 Pillow 纵向拼接。每次修改 SVG 后必须先重建导出页再截屏。
3. 运行平铺自检排除浏览器重复拼接坏图：

```bash
python scripts/check_tiling.py figure-output/fig1.png --json
```

半图平均灰度差同时小于 6 会提示 `suspected_tiling`（高度对称图需结合肉眼确认）。

## 二、RenderAudit v2 哈希绑定账本

每次准备交付前，先初始化与当前图片和规格文件 SHA-256 绑定的审核记录（`--clean-metadata` 会同步清除 PNG 冗余元数据）：

```bash
python scripts/audit_figure.py init \
  --spec figure-output/fig1.spec.json \
  --image figure-output/fig1.png \
  --out figure-output/fig1.audit.json \
  --clean-metadata
```

刚初始化的记录全部处于 `unverified`，此时跑 `validate` 返回退出码 `1`。只有实际看图并把逐节点、逐边和四连问的观察证据写入后，再次校验通过才返回 `0`；如果之后修改了图片或规格文件而未重新审核，`validate` 会因 SHA-256 不一致立刻返回 `2` 使旧记录失效。

```bash
python scripts/audit_figure.py validate \
  --spec figure-output/fig1.spec.json \
  --image figure-output/fig1.png \
  --audit figure-output/fig1.audit.json
```

## 三、视觉检查与拓扑四连问

打开最终 PNG（以及必要时的 PDF 渲染页），逐项核查四件事：

1. **箭头连接是否准确**：每条连线是否始于真实节点端口、终于真实目标端口，有没有空白起箭、外墙空指或箭头穿框？
2. **信息流是否完整**：有没有无意的孤岛板块、断头死路或漏掉的并行汇合？`bookend-12` 旗舰图是否构成唯一正向单链？
3. **清晰度与细节是否过关**：有没有缺字豆腐块、文字重叠、标签压线、多余顶底横幅、图例截断？缩到实际印刷宽度后小字和细线是否仍然清晰？
4. **读者能否快速看懂**：陌生读者能否在几秒内找到入口、顺着主干读完主要阶段并看清最终输出？

若当前环境支持委派独立多模态裁判（例如独立子代理或 GLM/Astra 视觉审核），把 PNG、图源、事实依据与验收清单交由裁判只读核验，要求按位置与像素证据返回 `PASS` 或 `FAIL`。环境不支持独立裁判时，主控亲自读图并在交付摘要中如实写明“已完成主控视觉检查，未委派独立裁判”；若完全无法读图，保持 `visual_review: pending`，严禁伪造 `PASS`。

发现缺陷时，先找根因再改图源（例如调整通道坐标、增宽容器或修正字体栈），重新导出并只对问题点及回归区做定向复查。

## 可选进阶：AI 概念插画与可编辑 PPTX

- **AI 概念插画**：生物医学机理、实验装置外观或风格探索等不要求密集公式和精确数据的画面，可调用当前会话的图像生成工具；凡含精确标签、数学符号或真实实验数值的图，仍优先用矢量图源绘制，或仅将 AI 底图作为无字背景层叠加矢量标签。
- **可编辑 PPTX**：用户明确需要把已通过视觉验收的图转成 PowerPoint 修改时，矢量架构图优先从结构化 JSON / SVG 节点坐标直接用 `python-pptx` 映射为原生形状、连线与真文本框；位图图源需先做文字定位与干净抹字再叠加真文本框，绝不把整张 PNG 贴进幻灯片冒充可编辑 PPT。
