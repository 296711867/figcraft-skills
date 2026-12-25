<div align="center">

# FigCraft

**把论文、实验数据和项目源码，画成可以直接投稿的科研图。**

简体中文 · [English](README_EN.md) · [零安装提示词](prompts/quick-start.md) · [安装与客户端配置](docs/installation.md) · [v1 迁移指南](docs/migration-v2.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Skill](https://img.shields.io/badge/skill-1%20unified%20entry-2B4C6F)](skills/figcraft/SKILL.md)
[![Chart Types](https://img.shields.io/badge/chart%20types-65-4D7C64)](skills/figcraft/references/chart-catalog.md)
[![Showcases](https://img.shields.io/badge/showcases-8%20reproducible-8B5E3C)](#实测样图全览)
[![LINUX DO](https://img.shields.io/badge/Community-LINUX%20DO-387BCD)](https://linux.do/)

</div>

让 AI 画论文配图，最让人头疼的通常是三件事：画出来像网页宣传卡片，文字压线或者公式乱码，数据点还被悄悄改过。

FigCraft 把整套科研出图流程收拢为**唯一一个自包含技能 `figcraft`**。装好后直接用自然语言把论文、数据表或参考截图发给 AI，它会自动选路线并写出可编辑图源，再导出矢量 PDF 和高清 PNG，最后对照渲染图逐项把关。

<p align="center">
  <img src="media/preview/figcraft-2.1.gif" alt="FigCraft 2.1 宣传片精选动态预览（9 秒纯矢量真实案例演示）" width="100%">
</p>

<p align="center">
  <sub><b>FigCraft 2.1 动态演示（36 秒 1080p 宣传片精选片段 · 全部画面直接挂载仓库真实样图）</b> · <a href="media/figcraft-2.1/README.md">宣传片确定性源码与复现说明</a> · <a href="media/preview/figcraft-2.1-poster.png">1080p 首帧海报</a></sub>
</p>

<p align="center">
  <img src="showcase/transformer-explainer/preview.png" alt="FigCraft 2.1 纯矢量论文机制图解（Transformer Editorial Mechanism Explainer）" width="100%">
</p>

<p align="center">
  <sub><b>旗舰样图 01：30 秒看懂论文机制图解（Editorial Explainer 纯矢量 · 180 mm PDF）</b> · <a href="showcase/transformer-explainer/figure.svg">可编辑 SVG</a> · <a href="showcase/transformer-explainer/figure.pdf">矢量 PDF</a> · <a href="showcase/transformer-explainer/generate.py">复现源码</a> · <a href="showcase/transformer-explainer/audit.json">端口级验收账本</a></sub>
</p>

<p align="center">
  <img src="showcase/3dgs-slam-pipeline/preview.png" alt="FigCraft 2.1 SCI 计算机视觉与机器人方法架构图（3DGS-SLAM 莫兰迪纯矢量）" width="100%">
</p>

<p align="center">
  <sub><b>旗舰样图 02：SCI 计算机视觉与三维重建方法图（3DGS-SLAM RGB-D 莫兰迪白底纯矢量 · 180 mm PDF）</b> · <a href="showcase/3dgs-slam-pipeline/figure.svg">可编辑 SVG</a> · <a href="showcase/3dgs-slam-pipeline/figure.pdf">矢量 PDF</a> · <a href="showcase/3dgs-slam-pipeline/generate.py">复现源码</a> · <a href="showcase/3dgs-slam-pipeline/audit.json">验收账本</a></sub>
</p>

---

## 30 秒上手

### 安装技能（只需注册 1 个入口）

```bash
# 需要 Node.js；未装 Node.js 可手动复制单个目录或用下方零安装提示词
npx skills add 296711867/figcraft-skills
```

全仓库只有一个技能目录 `skills/figcraft/`，兼容 Claude Code / Codex / Cursor / Antigravity / ZCode。装完不会往客户端里塞进一堆重复命令，手动安装也只需复制这一个目录，详见[安装指南](docs/installation.md)。

装好后把材料交给 AI，像平常一样提要求就行：

```text
阅读这篇论文的方法章节，帮我画一张双栏 180 mm 宽的 Figure 1。
用莫兰迪白底纯矢量风格，每个阶段嵌真实科学图元，保留可编辑 SVG 并检查所有箭头和数学符号。
```

```text
读完这篇论文后，给我画一张 30 秒就能看懂的纯矢量机制总览图（Editorial Explainer 风格），
用具体例子跑通输入到输出，带注意力热力图、残差连接和核心对比条，导出可编辑 SVG 和 180 mm 矢量 PDF。
```

```text
用这份冻结 CSV 画出消融小提琴图、森林图、Bland-Altman 和回归拟合四联图，
同时输出彩色版和黑白印刷安全版，导出 180 mm 600 dpi 的矢量 PDF 和 PNG。
```

### 暂时不想安装？复制提示词马上用

直接打开 [prompts/quick-start.md](prompts/quick-start.md) 或 [prompts/visual-explainer.md](prompts/visual-explainer.md) 复制整段提示词发给任意 AI，零配置就能体验同款制图与自查规范。[prompts/](prompts/README.md) 目录里也备好了各场景专项提示词。

---

## 项目总览：你手里有什么材料，就能画什么图

<p align="center">
  <img src="showcase/figcraft-overview/preview.png" alt="FigCraft 2.1 项目总览：从五类输入到统一技能路由、四大纯矢量引擎与质量门禁" width="100%">
</p>

<p align="center">
  <sub><b>FigCraft 2.1 整体架构与出图工作流（本图同样由库内纯矢量引擎直接绘制）</b> · <a href="showcase/figcraft-overview/figure.svg">可编辑 SVG</a> · <a href="showcase/figcraft-overview/figure.pdf">矢量 PDF</a> · <a href="showcase/figcraft-overview/generate.py">复现源码</a> · <a href="showcase/figcraft-overview/audit.json">验收账本</a></sub>
</p>

| 手里的材料 | 自动匹配的路线 | 最终拿到什么 |
|---|---|---|
| 论文全文或 arXiv 链接 | **论文机制图解与图单规划** | 30 秒看懂的纯矢量 Editorial Explainer 或温暖手抄报 Sketchnote，支持 1–10 张系列规划与具体例句的实时公式计算 |
| 投稿正文方法描述或模型代码 | **SCI 投稿方法架构图** | 莫兰迪白底纯矢量 SVG 与 PDF（附 2.5× 预览），无冗余顶底横幅，内置 36 种科学微图元与印刷字号换算 |
| CSV 或 JSON 实验结果 | **科研统计与数据保真重绘** | 20 类出版级统计模板，四套配色含黑白印刷安全版，默认去掉冗余顶标题并记录 SHA-256 来源 |
| 组会汇报或答辩材料 | **16:9 汇报幻灯片导演与合成** | 四套视觉风格与真实论文图表溯源挂载，`merge_deck.py` 保持比例不拉伸且白底不发黑，同时保留矢量 PDF 页 |
| 开源项目或系统源码 | **软件与多智能体架构图** | 核对真实代码关系，同一份声明支持五套皮肤一键切换，针对六类常见碰撞做布局避让与检查 |
| 模糊截图 / Mermaid / draw.io | **参考图复刻与离线导入重绘** | 几何探测提取盒边界与主色，或剥离草图杂乱布局并按出版规范重排为清晰矢量图 |

除了上面的核心工具，技能内部还打包了 **45 类通用图型布局规范**（覆盖时序图 / 状态机 / ER / 桑基 / 甘特等常见结构）以及 **20 类可直接运行的 Python 科研模板**，完整清单见 [65 类图型索引](skills/figcraft/references/chart-catalog.md)。

---

## 实测样图全览

仓库里全部 8 组展示样图均由本库脚本直接生成，每一组都附带复现源码和可编辑矢量文件，并配通过校验的 `audit.json` 验收账本，本地安装后可以原样跑出。

### 样图 03：SCI 生物医学时序架构图（bookend-12 莫兰迪白底纯矢量）

搭配首页的 3DGS-SLAM 视觉重建架构图，这张生物医学时序预警流水线展示了 `sci_arch_kit.py` 的 `bookend-12` 书挡对称布局：无外部装饰横幅，内部嵌入真实波形切片与 3D 时序卷积方块，再接特征门控和在线延迟曲线，适合双栏 180 mm 直接投稿。

<p align="center">
  <img src="showcase/sci-risk-pipeline/preview.png" alt="FigCraft 2.1 SCI 生物医学时序风险管线架构图（bookend-12 莫兰迪白底纯矢量）" width="100%">
</p>

<p align="center">
  <sub><a href="showcase/sci-risk-pipeline/figure.svg">可编辑 SVG</a> · <a href="showcase/sci-risk-pipeline/figure.pdf">矢量 PDF</a> · <a href="showcase/sci-risk-pipeline/generate.py">复现源码</a> · <a href="showcase/sci-risk-pipeline/audit.json">验收账本</a></sub>
</p>

### 样图 04：温暖手抄报风分步机制推导（Sketchnote 纯矢量 · 实时数学验证）

针对组会导读和课程讲解，`explainer_kit.py` 还支持 `mechanism-flow` 布局与明亮浅米白 `sketchnote` 色板。图中每一格点积分数和 Softmax 权重均由输入矩阵实时算出并校验行和为 1，既有手记的亲和感，也彻底避免 AI 生图算错数或拼错词以及像素模糊的问题。

<p align="center">
  <img src="showcase/transformer-explainer/attention_sketchnote.png" alt="FigCraft 2.1 温暖手抄报风自注意力分步计算纯矢量图" width="96%">
</p>

<p align="center">
  <sub><a href="showcase/transformer-explainer/attention_sketchnote.svg">可编辑 SVG</a> · <a href="skills/figcraft/examples/specs/attention-mechanism.json">实时计算规格 JSON</a></sub>
</p>

### 样图 05：消融实验与一致性统计四联图（彩色 + 黑白印刷安全双版本）

同一份确定性合成实验规格（`spec.json`），一次调用 `render.py` 画出小提琴分布和跨基准 95% CI 森林图，以及 Bland-Altman 一致性检验与算力缩放 OLS 回归四联图。切换 `--palette grayscale` 后自动为小提琴叠加斜线填充纹理，确保论文黑白打印后各组依然清晰可辨。

<p align="center">
  <img src="showcase/ablation-and-stats/preview.png" width="49%" alt="FigCraft 2.1 消融与统计四联图（nature 彩色版）">
  <img src="showcase/ablation-and-stats/variant_grayscale.png" width="49%" alt="FigCraft 2.1 消融与统计四联图（grayscale 黑白印刷安全带纹理版）">
</p>

<p align="center">
  <sub><b>左：nature 彩色投稿版 · 右：grayscale 黑白印刷安全版（自动叠纹理）</b> · <a href="showcase/ablation-and-stats/figure.svg">可编辑 SVG</a> · <a href="showcase/ablation-and-stats/figure.pdf">矢量 PDF</a> · <a href="showcase/ablation-and-stats/generate.py">复现脚本</a> · <a href="showcase/ablation-and-stats/audit.json">验收账本</a></sub>
</p>

### 样图 06：分类模型评估四联图（180 mm · 600 dpi · 纯矢量）

四个子图全部读取同一份冻结预测表 `showcase/model-evaluation/data/predictions.json`。混淆矩阵改用矢量矩形和矢量色条绘制，SVG 与 PDF 均无内嵌位图。单图默认隐藏顶部冗余大标题，把说明留给论文图注。

<p align="center">
  <img src="showcase/model-evaluation/preview.png" alt="FigCraft 2.1 四联模型评估纯矢量样图" width="94%">
</p>

<p align="center">
  <sub><a href="showcase/model-evaluation/figure.svg">可编辑 SVG</a> · <a href="showcase/model-evaluation/figure.pdf">矢量 PDF</a> · <a href="showcase/model-evaluation/generate.py">复现脚本</a> · <a href="showcase/model-evaluation/data/predictions.json">冻结数据（合成演示）</a> · <a href="showcase/model-evaluation/audit.json">验收账本</a></sub>
</p>

### 样图 07：16:9 学术汇报幻灯片安全合成（4/4 纯矢量 PDF 页面）

面向组会汇报和论文答辩，`merge_deck.py --fit contain` 把纯矢量封面页与三张真实生成的 FigCraft 矢量 PDF 直接拼装为统一 `960 × 540 pt` 的 16:9 演示文稿。整套演示 PDF 四页全为纯矢量留白居中，不拉伸变形，不出现透明通道变黑。

<p align="center">
  <img src="showcase/slide-deck-preview/preview.png" alt="FigCraft 2.1 16:9 学术汇报幻灯片四页总览（4/4 纯矢量 PDF 页面）" width="96%">
</p>

<p align="center">
  <sub><a href="showcase/slide-deck-preview/demo-deck.pdf">下载 4 页纯矢量演示 PDF</a> · <a href="showcase/slide-deck-preview/generate.py">复现脚本</a> · <a href="showcase/slide-deck-preview/audit.json">验收账本</a></sub>
</p>

### 样图 08：多智能体协作架构（一套图源，五套风格换肤）

几何坐标和节点文案与视觉皮肤完全分离。只改一个 `--style` 参数，同一张架构图就能在粉彩卡片（`pastel`）和论文白底（`academic`）之间切换，也能切出科研莫兰迪（`morandi`），以及面向汇报的 `web` 与深色 `tech` 皮肤，无需重调任何连线。

<p align="center">
  <img src="showcase/multi-agent-workspace/preview.png" alt="FigCraft 2.1 多智能体协作架构图（粉彩卡片风）" width="96%">
</p>

<p align="center">
  <img src="showcase/multi-agent-workspace/variant_academic.png" width="48%" alt="同一份图源切换为 academic 科研风">
  <img src="showcase/multi-agent-workspace/variant_tech.png" width="48%" alt="同一份图源切换为 tech 深色科技风">
</p>

<p align="center">
  <sub><a href="showcase/multi-agent-workspace/figure.svg">可编辑 SVG（pastel）</a> · <a href="showcase/multi-agent-workspace/generate.py">一源多风格脚本</a> · <a href="showcase/multi-agent-workspace/spec.json">结构声明 JSON</a> · <a href="showcase/multi-agent-workspace/audit.json">验收账本</a></sub>
</p>

### 参考图高保真复刻（几何探测 → 矢量还原）

面对位图截图，先跑 `probe_geometry.py` 测出盒子边界与文字行基线，并提取真实色值，再在原坐标系里还原清晰矢量图。更多历史实战与网站源码案例见 [showcase/legacy/](showcase/legacy/README.md)。

<p align="center">
  <img src="showcase/legacy/before_after_ecg.png" width="100%" alt="ECG 前缀分类器位图复刻前后对比">
</p>

<p align="center">
  <img src="showcase/legacy/before_after_mlp.png" width="48%" alt="三层全连接网络复刻对比">
  <img src="showcase/legacy/before_after_roadmap.png" width="48%" alt="技术路线图矢量重绘对比">
</p>

---

## 为什么这套方案画出来的图更稳

1. **印刷尺寸反推字号**
   画布上的字号直接按目标印刷宽度（89 mm 单栏或 180 mm 双栏）反算真实磅值，避免屏幕看着清楚、插进论文却小到糊成一团。
2. **投稿与图解各守边界，36 种微图元开箱即用**
   SCI 投稿图沿用书挡对称标题和莫兰迪白底规范，彻底去掉宣传式横幅；面向陌生读者的机制图解采用语义色板和具体运行例句，并配残差汇合端口。两套路线共享 36 种参数化矢量微图元（如正弦位置编码与下三角因果掩码，以及多层感知机和交叉注意力概率柱表），告别空心文字框。
3. **跨平台数学排版避免乱码**
   自带 `math_line()` 显式上下标排版与 CairoSVG 静态体检，自动拦截居中 `<tspan>` 错位和原始 LaTeX 符号泄漏，也检查外链字体和印刷字号下限（加 `--strict-font-floor` 后任何可见文字均须 ≥ 6 pt）。
4. **机器体检与端口级视觉核验双保险**
   每张图都绑定 `RenderAudit v2`（`audit_figure.py`）的 SHA-256 校验账本，支持到端口级别的连线核验（如区分 Cross-Attention 的 `Q / K / V` 端口与每条残差旁路）。图源或成品只要改过一个像素，旧验收记录就会自动失效。

---

## 本地命令速查

仅生成可编辑 SVG 时只需要 Python 3.10+ 标准库。需要运行统计图和一键导出 PDF/PNG 时，先执行 `pip install -r skills/figcraft/requirements.txt`。

```bash
# 环境与字体诊断
python skills/figcraft/scripts/doctor.py

# 查看 65 类图型清单
python skills/figcraft/scripts/render.py --list

# 生成 30 秒看懂的纯矢量论文机制图解（Editorial / Sketchnote）
python skills/figcraft/scripts/explainer_kit.py --self-test --layout encoder-decoder --out figure-output/transformer
python skills/figcraft/scripts/explainer_kit.py --self-test --layout mechanism-flow --theme sketchnote --out figure-output/attention

# 生成 SCI 架构图示例（导出 SVG + PDF + 2.5x PNG + 静态体检）
python skills/figcraft/scripts/sci_arch_kit.py --self-test --out figure-output/sci-demo

# 生成四套色板中的科研统计图（含黑白印刷安全 grayscale）
python skills/figcraft/scripts/render.py --spec skills/figcraft/examples/specs/roc.json --palette morandi --out figure-output

# 同一图源一键输出五套系统架构皮肤
python skills/figcraft/scripts/system_arch.py --self-test --style all --out figure-output/sys-demo

# 将多张成品图安全合成为 16:9 PPTX 与矢量保真 PDF
python skills/figcraft/scripts/merge_deck.py figure-output/deck --fit contain --format pptx,pdf

# 生成离线可搜索 65 类画廊
python skills/figcraft/scripts/gallery.py --render-demos --out figure-output/gallery.html

# 运行全套行为与分发测试
python skills/figcraft/scripts/check.py --full
python tools/check_distribution.py
```

---

## 仓库结构

```text
figcraft-skills/
├── skills/figcraft/          # 唯一可安装的自包含技能包（仅此一份 SKILL.md）
│   ├── SKILL.md              # 统一入口与自然语言路由
│   ├── agents/openai.yaml    # 客户端展示元数据
│   ├── assets/catalog.json   # 65 类图型单一事实源
│   ├── references/           # 按需加载的路线规范（含机制图解、图单规划与幻灯片导演）与 45 类布局指导
│   ├── scripts/              # 核心绘图引擎、Explainer、Deck 合成器、Linter、RenderAudit 与导入器
│   └── examples/specs/       # 20 类统计模板与 5 份架构/机制图解示例 JSON
├── prompts/                  # 零安装复制即用提示词（中英文）
├── showcase/                 # 8 组全流程可复现样图（项目总览、3DGS-SLAM、机制图解、统计与 16:9 幻灯片）及历史案例
├── media/                    # 36 秒 1080p 宣传片确定性源码（直连 showcase 实拍素材）与 9 秒精选预览 GIF
├── docs/                     # 安装指南、v2 迁移说明与验收矩阵
└── tools/                    # 单技能分发校验与全仓断链检查
```

## 致谢与许可

- 本开源项目链接并认可 [LINUX DO](https://linux.do/) 社区，感谢社区朋友的反馈与讨论。
- 依据 MIT 许可整合了上游开源项目的布局参考与审计思想，详情见 [NOTICE.md](NOTICE.md)。
- 仓库代码按 [MIT License](LICENSE) 开源。展示样图基于公开经典方法或明确标注的合成演示数据生成，仅供复现测试，请勿直接照搬至个人投稿正文。
