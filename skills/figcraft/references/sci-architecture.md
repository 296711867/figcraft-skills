# SCI 方法架构图规范（路线 A）

用于论文 Figure 1、算法总览图、多阶段模型框架与技术路线图。本路线以莫兰迪白底纯矢量范式为核心，直接对应 `scripts/sci_arch_kit.py`。

## 视觉红线

投稿用方法图最容易显得粗糙的几类问题，必须在出图前全部避开：

1. **不加图顶大标题与栏目横幅**：论文的 `\caption{}` 已经交代图名和总览，图内顶端直接从模块边框开始，省去无效空白和重复标题。
2. **不加图底公式总结栏**：不要在画布最下方铺一条横跨全宽的损失函数汇总栏或长段文字。公式就近贴在对应子框内，长推导留在正文。
3. **拒绝网页卡片与圆角胶囊**：关闭投影、渐变、Canva 椭圆胶囊和糖果色满铺底。画布、阶段外框与子框内底统一用纯白 `#FFFFFF`，仅用齐边哑光莫兰迪色带区分阶段。
4. **严格端口对端口连线**：每条箭线必须始于真实子框端口、终于真实子框端口，禁止从空白处起箭、禁止大框外墙互指、禁止留出没有出线的孤岛板块。

## 莫兰迪配色与书挡对称布局

`scripts/core/style_presets.py` 内置 6 组莫兰迪阶段色，一张图通常选用 3 到 4 组：

| 语义角色 | 色带填充 | 边框与线条 | 深色文字/箭头 |
|---|---|---|---|
| 输入与物理对齐（sand） | `#E9D9C5` | `#B89B78` | `#7D6242` |
| 主干编码与动力学（blue） | `#B4C8DC` | `#4B6F91` | `#2B4C6F` |
| 在线推理与融合（sage） | `#C2D8CA` | `#4D7C64` | `#2F5B46` |
| 风险校准与告警（amber） | `#E8C39E` | `#B57B45` | `#845222` |
| 消融对比与掩码（rose） | `#E2B8B4` | `#A66A65` | `#7B4440` |
| 统计检验与记忆（lavender） | `#CFC3DE` | `#7D6B99` | `#564572` |

在旗舰 `bookend-12`（2×2 阶段、每阶段 3 个子框）布局中：
- 上排 `(a)` 与 `(b)` 的莫兰迪标题条位于外框顶部；
- 下排 `(c)` 与 `(d)` 的莫兰迪标题条位于外框底部；
- 这样 `B3.bottom → C1.top` 的跨阶段下行折线直接进入 `C1` 顶端口，绝不会穿过或遮挡 `(c)` 的标题文字。

## 四种内置布局与选型

`scripts/sci_arch_kit.py` 支持四种布局，按算法真实拓扑选择，绝不为了套模板篡改模型关系：

| 布局 | 适用拓扑 | 命令参数 |
|---|---|---|
| `bookend-12` | 四阶段端到端训练与推理流程（2×2×3 单链旗舰） | `--layout bookend-12` |
| `columns` | 三阶段编码器、核心模块与解码器 | `--layout columns` |
| `two-row` | 上行离线训练、下行在线推理（自由节点数） | `--layout two-row` |
| `layered` | 自上而下的多层网络或抽象栈 | `--layout layered` |

如果算法本身包含残差跳跃、并行双分支或循环反馈，在 JSON 的 `edges` 中如实声明，或基于 `SCIFigure` 类直接扩展。

## 26 个内置科学微图元

白底子框内部优先放真实工程或数学示意，避免清一色纯文字框。`scripts/core/glyphs.py` 提供 26 个统一边界框的纯矢量图元（运行 `python scripts/sci_arch_kit.py --list-glyphs` 查看清单）：

- **时序与信号**：`waveform`、`sliding_window`、`multichannel`、`rising_edge`
- **深度学习**：`tcn_3d`、`tokens`、`layer_stack`、`attention_matrix`、`feature_map`
- **概率统计**：`gaussian`、`skewed_bell`、`bimodal`、`confidence_band`
- **几何与物理**：`velocity_triangle`、`trajectory`、`vector_field`、`grid_sample`
- **分析与决策**：`heatmap_matrix`、`bar_ablation`、`monotone_hazard`、`threshold_gate`、`calibration_curve`
- **控制与状态**：`padlock`、`gate_switch`、`branch_merge`、`check_cross`

## 数学排版与零豆腐块规范

- 英文正文与数学符号优先使用 `Cambria / Cambria Math`（macOS 与 Linux 自动回退至 `STIX Two Text / STIX Two Math / DejaVu Serif`）。
- JSON 的 `formula` 与跨阶段 `label` 支持简洁的下标与上标写法（如 `X_{1:t} ∈ ℝ^{T×C}`、`ℒ = 𝔼‖v_θ − v*‖²`）。`core/svg_primitives.py` 中的 `math_line()` 会自动把上下标拆成独立左对齐 `<text>`，彻底规避 CairoSVG 在 `text-anchor="middle"` 内嵌 `<tspan>` 时的错位问题，也不会向画面泄漏原始下划线或花括号。
- 对勾与叉号统一用矢量 `<path>`（`check_cross` 图元），不依赖字符 `✓ / ✕`。

## 快速使用

```bash
python scripts/sci_arch_kit.py --spec examples/specs/sci-pipeline.json --width-mm 180 --out figure-output/fig1
```

需要配合外部审稿模型（如 GPT-6.3-Astra）先拟定 12 子框蓝图再编码时，让其按上述 JSON 结构输出四个阶段、每个子框的图元名、紧凑公式与跨阶段标签，核对与论文代码 `forward()` 一致后再生成 SVG 并执行视觉验收。
