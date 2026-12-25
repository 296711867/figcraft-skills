# 科研统计图与冻结数据重绘规范（路线 B）

用于实验结果对比、模型评估、消融分析、相关性诊断以及已有数据图的高清矢量重绘。直接对应 `scripts/render.py`。

## 数据保真底线

图上的每一个点、柱高、误差棒和曲线都是真实实验记录。

1. **只从冻结表格读取**：重绘已有实验图时，先定位真实的原始 CSV 或 JSON 结果文件，核对列名、行数与样本量，逐行复用原有聚合与配对逻辑，绝不手挪数据点或靠目测补数。
2. **显式声明来源**：真实数据规格必须填写 `provenance.source`（建议同时记录筛选规则、缺失值处理与样本量）；演示图必须显式设置 `synthetic: true` 并带有 `SYNTHETIC DEMO` 水印，严禁当作实验结果使用。
3. **严格区分不确定性定义**：CI、SD、SE、IQR 与预测区间不可互换。误差棒、置信带与森林图必须填写 `interval_label`，缺失时渲染器会直接报错。
4. **区分新绘与忠实复刻**：新绘投稿图可优化配色与排版；忠实复刻已有实验图时保持原有视觉编码（颜色、标记、坐标范围、对数刻度），只修复裁切、文字重叠并升级矢量和 600 dpi 输出。

## 20 类可直接运行的模板

完整 JSON 示例均在 `examples/specs/` 下：

| 类别 | 模板 ID | 关键输入字段 |
|---|---|---|
| 分布对比 | `histogram`、`box`、`violin`、`ecdf` | `values` 或 `groups=[{label, values}]` |
| 不确定性 | `errorbar`、`confidence-band`、`forest` | `x, y, lower, upper, interval_label`（森林图用 `labels, effect`） |
| 回归诊断 | `regression`、`residual`、`qq`、`bland-altman` | `x, y` / `fitted, residuals` / `values` / `a, b` |
| 分类评估 | `roc`、`precision-recall`、`calibration`、`confusion` | `y_true, score` 或多模型 `series=[{label, y_true, score}]`；`matrix, labels` |
| 矩阵与场 | `correlation`、`contour`、`surface` | `matrix, labels` / `x, y, z` |
| 信号与组合 | `spectrogram`、`multi-panel` | `signal, sample_rate` / `panels=[...], columns` |

### 关键统计口径

- **ROC / PR**：支持多模型 `series` 同图对比；同分阈值按真实并列规则合并处理；ROC AUC 采用梯形积分，PR AP 采用 `sum(Δrecall × precision)`，并绘制正类先验基线。
- **混淆矩阵与相关矩阵**：默认用纯矢量矩形绘制（SVG 和 PDF 零嵌位图），相关矩阵固定采用以 0 为中心的发散色带（-1 到 1）。
- **箱线图与小提琴图**：灰度模式下自动叠加斜线纹理（hatch），确保黑白打印依然清晰可辨。
- **Bland-Altman / Q-Q / 回归**：Bland-Altman 采用样本标准差 `ddof=1` 与 `±1.96 SD` 一致性限；Q-Q 参考线过第一和第三四分位；回归只绘 OLS 拟合线，不虚构置信带或显著性星号。

## 四套出版配色与标题策略

```bash
python scripts/render.py \
  --spec examples/specs/roc.json \
  --palette morandi \
  --title-mode auto \
  --width-mm 89 \
  --dpi 600 \
  --out figure-output
```

- `--palette` 可选 `morandi`（默认，与 SCI 架构图呼应）、`nature`（清亮高对比多方法色）、`okabe-ito`（色觉障碍安全色）、`grayscale`（黑白打印专用，兼顾线型与纹理）。保留 `--color` 作为 `okabe-ito` 的旧参数别名。
- `--title-mode` 默认为 `auto`：单图隐藏画布顶部大标题（标题写入元数据，由论文 `\caption{}` 承担），多面板保留 `(a) ...`、`(b) ...` 简洁子图标题而不堆砌冗余总标题。汇报场合可改传 `--title-mode all`。

## Matplotlib 实测踩坑清单

编写定制 Matplotlib 脚本时提前避开以下高发问题：

1. **对数轴禁用线性文字偏移**：`ax.text(x - 0.15, ...)` 在 log 轴可能落到负值导致 600 dpi 栅格化崩溃，必须改用乘法偏移（如 `x * 1.25`）。
2. **贴边补丁被静默裁切**：`FancyBboxPatch` 贴近坐标轴边缘时底边圆角易被裁剪，留出大于 `pad` 的边距或设 `clip_on=False`。
3. **多行标注对齐方式**：多行文本默认 `va="baseline"` 会让首行压住数据点，放到点下方时改 `va="top"`。
4. **字体与导出**：导出矢量 PDF 设 `pdf.fonttype = 42`（TrueType 可编辑文本），SVG 设 `svg.fonttype = "none"`；用 `matplotlib.rc_context()` 局部生效，避免污染后续图表；`savefig` 显式传入 `dpi`。
5. **诚实标注混合矢量**：`surface`、`spectrogram` 等含栅格图层时，`manifest.json` 会自动标注 `pure_vector: false`，交付说明随之如实呈现。
