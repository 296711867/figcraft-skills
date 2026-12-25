# 学术汇报与视觉幻灯片导演指南

用于把论文、技术报告或实验结论整理成一套风格统一、信息克制的 16:9 汇报幻灯片，并安全合成为 `.pptx` 与矢量保真 `.pdf`。

核心原则与单纯依赖 AI 生图不同：**能用 FigCraft 矢量引擎画准的方法图、机制图和真实统计图，优先用矢量输出保证零错字与数据保真；真实论文图表与实验截图直接溯源挂载；仅在封面、章节过渡页或纯氛围背景时按需使用图像生成。**

## 一、四套视觉导演风格

整套幻灯片只选一套风格、最多 1 至 2 个强调色，保持字体气质与留白密度前后一致：

| 导演风格 | 适用场景 | 视觉规则与推荐引擎 |
|---|---|---|
| `journal-minimal` | 组会、学术答辩、论文汇报（默认） | 纯白或极浅灰底，克制学术配色，主图占画面 65%–80%；优先嵌入 `sci_arch_kit.py`、`explainer_kit.py` 与 `render.py` 矢量成品 |
| `business-research` | 行业研究、技术评审、决策汇报 | 炭黑配海军蓝/青色单强调色，结论前置标题 + 大数字指标卡 + 真实数据横条图 |
| `warm-notes` | 课程讲解、论文学习笔记、技术科普 | 明亮浅米白 `#FFF9EE`，手记虚线框架与编号步骤；优先配合 `explainer_kit.py --theme sketchnote` |
| `liquid-glass` | 产品发布、高冲击力封面与章节页 | 柔和流光渐变底 + 半透明磨砂面板承载真实截图与精炼标题；不用于密集公式与实验表格页 |

## 二、逐页大纲结构（一页只讲一个观点）

推荐 8–12 页学术汇报节奏：`cover → problem → context → method-overview → mechanism-detail (×2) → evidence → comparison → limitation → takeaway`。每页大纲固定记录以下字段：

```yaml
slide: 4
role: mechanism-detail
claim: Cross-attention aligns decoder queries with encoder memory keys and values
layout: evidence-panel
source_visual:
  source: paper.pdf
  page: 3
  figure: "Figure 1"
  operation: crop
  placement: left
generated_visual:
  engine: explainer_kit.py
  spec: transformer-explainer.json
revision:
  keep: [topology, color-semantics, source-figure]
  change: [label-density, right-margin]
  avoid: [invented-numbers, decorative-icons]
```

## 三、真实素材挂载策略（Source Visuals）

遇到高质量的原论文架构图、真实基准曲线、实验表格或产品界面截图，优先挂载真实素材而不是凭空重画：

| 挂载模式 | 适用位置 | 处理方式 |
|---|---|---|
| `hero-crop` | 封面或章节页 | 裁取原图最具代表性的局部作为视觉锚点 |
| `figure-remix` | 方法总览页 | 保留真实结构关系，用矢量标注和局部放大重组视觉层级 |
| `evidence-panel` | 结果证据页 | 左侧写 1 句核心结论，右侧挂载真实实验曲线或 `render.py` 矢量图 |
| `zoom-inset` | 细节对比页 | 原图缩略配高亮框线，右侧放局部清晰放大区 |
| `glass-mounted` | `liquid-glass` 章节页 | 将真实截图装入干净半透明面板，禁止篡改截图内文字与数据 |
| `paper-strip` | 消融或样例墙 | 多组真实定性样例等高横排对齐 |

凡使用真实素材，必须在大纲中注明源文件、页码或图号与裁切范围；若无真实冻结表格，不得凭低清截图猜测数字重绘。

## 四、Keep / Change / Avoid 局部返修协议

修改某一页时始终先改源文件（JSON 规格、脚本或大纲），保留旧版不静默覆盖，并把返修指令收敛为具体视觉动作：
- **Keep**：明确锁定不能动的部分（例如颜色语义、节点拓扑、真实截图）。
- **Change**：只列出需要调整的具体项（例如缩减标签字数、改为白底、加宽右侧通道）。
- **Avoid**：点名上一版暴露的具体缺陷（例如留白过大、文字逼近边框）。

## 五、安全合成 16:9 PPTX 与矢量保真 PDF

所有页面准备就绪后，使用 `scripts/merge_deck.py` 合成交付包：

```bash
# 按显式清单合成（推荐，自动避免混入历史失败备份页）
python scripts/merge_deck.py --manifest deck/deck.json --out deck/presentation --fit contain --format pptx,pdf

# 或扫描按数字前缀命名的目录（仅识别 01-*.png / 1.png 等正式页）
python scripts/merge_deck.py deck/ --fit contain --expect 10 --format pptx,pdf
```

关键保障：
- **比例不拉伸**：默认 `--fit contain` 等比居中，4:3 与竖版图均不变形；透明底 PNG 自动压在纯白底上，绝不发黑；自动校正 JPEG EXIF 方向。
- **PDF 统一物理页幅与矢量保真**：每页固定 `960 × 540 pt`（标准 16:9）；当页面本身为 `.pdf` 或同名旁路存在矢量 `.pdf` 且安装了 `pymupdf` 时，直接以原生矢量页嵌入，放大无限清晰。
- **交付属性诚实**：整页图片合成的 `.pptx` 在报告中明确标记为 `delivery_mode: "image-based"`，绝不冒充逐元素原生可编辑幻灯片；需要原生可编辑文本框与形状时，参见 [acceptance-and-export.md](acceptance-and-export.md#可选进阶ai-概念插画与可编辑-pptx)。
