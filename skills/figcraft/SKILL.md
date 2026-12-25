---
name: figcraft
description: >-
  绘制、重绘和优化科研论文配图、SCI 顶刊方法架构图（莫兰迪白底纯矢量 + 端口对端口拓扑 + 36 种科学微图元）、
  30 秒看懂的论文机制图解与手抄报笔记（Editorial Explainer / Sketchnote）、系列图单规划、
  20 类可直接运行的科研统计图、45 类通用图型规范、5 套系统与多智能体架构皮肤、
  16:9 学术汇报幻灯片视觉导演与安全合成（PPTX / 矢量 PDF）、位图参考图几何探测复刻，以及 Mermaid / draw.io / Excalidraw 导入重绘。
  自动产出可编辑图源、SVG、PDF、高清 PNG 与端口级 RenderAudit v2 验收记录。
  Use when creating, redrawing, vectorizing, explaining, or auditing paper figures, scientific charts, mechanism explainers, architecture diagrams, or research slide decks.
license: MIT
metadata:
  version: "2.1.0"
---

# FigCraft · 科研与技术配图统一技能

把用户提供的论文草稿、冻结实验数据、项目源码或参考截图，变成清晰、准确、可编辑、经过实际视觉验收的出版级图表。用户无需记住子技能名称，直接用自然语言说明需求即可。

## 1. 先定事实，再选路线

先从用户输入中提取核心关系、使用场景（投稿论文 / 答辩汇报 / 技术文档）和物理印刷宽度（双栏默认 `180 mm`，单栏默认 `89 mm`）。能直接确定的细节简短说明后推进；缺少真实实验数据、关键模块关系或统计口径时再询问。

按任务自动路由，**只读取当前任务所需的参考文件**：

| 用户需求 | 必读参考 | 核心脚本 |
|---|---|---|
| **SCI 投稿方法架构图 / Figure 1 / 盲审正文图** | [references/sci-architecture.md](references/sci-architecture.md) | `scripts/sci_arch_kit.py` |
| **论文机制图解 / README 首屏 / 30 秒看懂 / 手抄报笔记** | [references/explainer.md](references/explainer.md) | `scripts/explainer_kit.py` |
| **读论文规划系列方法图单（1–10 张）** | [references/paper-storytelling.md](references/paper-storytelling.md) | 按单张定位调用对应矢量脚本 |
| **学术汇报 / 组会答辩 16:9 幻灯片与真实图挂载** | [references/deck-direction.md](references/deck-direction.md) | `scripts/merge_deck.py` |
| **科研统计图 / 实验结果 / 消融 / 冻结数据重绘** | [references/data-plotting.md](references/data-plotting.md) | `scripts/render.py` |
| **软件 / 游戏 / 多智能体 / 多风格系统架构图** | [references/system-architecture.md](references/system-architecture.md) | `scripts/system_arch.py` |
| **位图参考图复刻 / Mermaid·draw.io·Excalidraw 导入** | [references/recreate-and-import.md](references/recreate-and-import.md) | `scripts/probe_geometry.py`、`scripts/importers/` |
| **45 类通用图型（时序/泳道/桑基/状态机/ER 等）** | [references/chart-catalog.md](references/chart-catalog.md) → `references/layouts/types/type-<id>.md` | 手写参数化 SVG + `scripts/export_and_lint.py` |
| **设计原理与出版尺寸标准（首次或存疑时）** | [references/method-principles.md](references/method-principles.md) | `scripts/core/typography.py` |
| **导出、静态体检、RenderAudit 与视觉验收（交付必读）** | [references/acceptance-and-export.md](references/acceptance-and-export.md) | `scripts/export_and_lint.py`、`scripts/audit_figure.py` |

优先级顺序：**用户明确要求 → 事实与数据保真 → 参考图复刻约束 → 交付用途与印刷尺寸 → 默认视觉风格**。未说明用途的普通算法框架图默认走 SCI 莫兰迪投稿路线；明确要求“30 秒看懂”“机制图解”“放 README”或“带具体例子讲解”时自动切到 `explainer_kit.py`。

## 2. 不可妥协的四条底线

1. **事实与数据零造假**：数据图严格读取真实冻结表格，保留原始单位、样本量、配对关系和统计定义（CI / SD / SE 不可混用）；项目系统图核对真实源码，不把计划功能画成已实现；合成演示图必须显式标明 `SYNTHETIC DEMO`，不得冒充实验结果。
2. **投稿图与机制图边界清晰**：投稿用 SCI 方法架构图默认采用**莫兰迪白底 + 齐边顶栏 + 书挡对称标题 + 衬线数学字形**范式，**禁止**图顶大标题、**禁止**图底公式总结条、**禁止** Canva 椭圆胶囊、**禁止**无源断头箭头；面向独立阅读的**机制图解（`explainer`）**则允许清晰主标题、语义颜色箭头图例、具体运行例句与底部核心对比条，同时严格保证数值求和与因果掩码准确、全图可见印刷字号不小于 `6.0 pt`。两种路线均优先用 36 种真实科学微图元代替空洞纯文字方块。
3. **脚本与源图即单一事实源**：所有会修改的图保留 Python 脚本或 JSON 规格；不手改导出 PNG；`web` 与 `tech` 皮肤仅用于汇报或大屏，不用于期刊投稿正文。
4. **先看实际渲染图，再签收**：自动测试通过或文件生成成功不等于视觉验收通过。交付前必须运行静态体检并打开最终 PNG / PDF 逐项核对；环境无读图能力或无独立裁判时如实标记 `visual_review: pending`，绝不伪造 `PASS`。

## 3. 标准五步执行流

1. **冻结事实与规格**：确认节点、连线、数据来源或参考图几何（位图复刻先跑 `probe_geometry.py`，导入文件先跑 `scripts/importers/*_extract.py`），写入输出目录（始终写入用户项目工作区，不写入技能安装目录）。
2. **生成可编辑图源**：
   - SCI 架构图：调用 `scripts/sci_arch_kit.py`（支持 `bookend-12`、`columns`、`two-row`、`layered` 四种布局与 36 个科学微图元），或导入 `scripts/core/` 编写定制脚本。
   - 论文机制图解：调用 `scripts/explainer_kit.py`（支持 `encoder-decoder` 与 `mechanism-flow` 布局，以及 `editorial` / `sketchnote` 两套主题），内建数学校验与端口级拓扑检查。
   - 科研统计图：调用 `scripts/render.py --spec <spec.json> --palette morandi|nature|okabe-ito|grayscale --out <dir>`（默认 `title-mode=auto` 隐藏冗余顶标题）。
   - 系统与多风格图：调用 `scripts/system_arch.py --spec <spec.json> --style pastel|academic|morandi|web|tech|all`。
   - 汇报幻灯片合成：调用 `scripts/merge_deck.py --manifest <deck.json> --out <deck> --fit contain --format pptx,pdf` 安全输出统一 16:9 演示稿。
3. **静态体检与导出**：对 SVG 运行 `scripts/export_and_lint.py --svg <fig.svg> --width-mm 180`，一次完成 XML/ID/CairoSVG 居中 `tspan`/原始 LaTeX 泄漏/字体/最小印刷字号检查，并导出矢量 PDF 与高清 PNG（缺 `cairosvg` 时自动提示并用 `--browser-pages` 生成防平铺内联 HTML 页，导出后用 `scripts/check_tiling.py` 自检）。
4. **视觉验收与根因修复**：
   - 用 `scripts/audit_figure.py init --spec <spec> --image <png> --out <audit.json> --clean-metadata` 生成绑定 SHA-256 的 `RenderAudit@2` 账本。
   - 打开最终 PNG 按**拓扑四连问**逐像素检查：(1) 箭头是否端口对端口准确连接；(2) 信息流是否完整无孤岛死路；(3) 文字、数学符号、图例、边界缩至印刷尺寸后是否清晰零碰撞；(4) 读者能否在 3 秒内顺着连线读懂主流程。
   - 发现问题回到图源修根因、重新导出并复查，再跑 `scripts/audit_figure.py validate`。
5. **诚实交付**：交付可编辑图源（`.py` / `.json`）、`.svg`、`.pdf`、高清 `.png`、`.manifest.json` 与 `.audit.json`，如实标明纯矢量或混合矢量属性及视觉复核状态。

## 4. 常用自检与诊断命令

以下命令在 `skills/figcraft/` 目录或通过技能绝对路径执行（使用当前环境的 Python）：

```bash
python scripts/doctor.py
python scripts/render.py --list
python scripts/sci_arch_kit.py --self-test --out figure-output/sci-demo
python scripts/explainer_kit.py --self-test --layout encoder-decoder --out figure-output/explainer-demo
python scripts/system_arch.py --self-test --style pastel --out figure-output/sys-demo
python scripts/check.py
python scripts/gallery.py --render-demos --out figure-output/gallery.html
```

可选进阶需求（概念插画生图或交付后转为可编辑 PPTX）详见 [references/acceptance-and-export.md](references/acceptance-and-export.md#可选进阶ai-概念插画与可编辑-pptx)。
