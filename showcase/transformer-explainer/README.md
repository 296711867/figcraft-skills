# 样图 04：论文机制图解（Transformer Editorial Explainer 与 Sketchnote）

本案例演示 `scripts/explainer_kit.py` 的纯矢量机制图解能力，面向“没读过原文也能 30 秒看懂”的独立阅读场景（README 首屏、论文解读、课程讲义与组会汇报）：

- **纯矢量零错字、180 mm 印刷达标**：全图所有可见文字在 180 mm 印刷宽度下均不小于 `6.0 pt`（开启 `--strict-font-floor` 硬门禁），PDF 与 SVG 不含任何内嵌位图；
- **语义颜色与真实执行顺序一致**：Encoder 蓝（自顶向下 `Self-attention → LayerNorm → Feed-forward → LayerNorm`），Decoder 紫（自底向上 `Masked self-attention → Cross-attention → Feed-forward → LayerNorm`），Cross-attention 橙（`K/V` 来自 Encoder memory，`Q` 来自 Decoder），输入输出绿，残差汇合 `⊕` 后再接淡黄 `LayerNorm`；
- **数学与例句完全自洽**：采用具体英译法例句（6 词源句 `I see the cat right now` 对应 6×6 自注意力，4 词解码前缀 `<bos> je vois le` 对应 4×4 严格下三角因果掩码与 4×6 交叉注意力，预测下一词 `chat 0.62`），概率柱图与概率表读取同一组归一化数组；
- **附带温暖手抄报风分步机制图（`attention_sketchnote.png`）**：基于明确数值矩阵实时计算 `S = QKᵀ / √dₖ`、`A = softmax(S)` 与 `Z = AV` 全部三个矩阵，兼顾手记亲和感与矢量精确度。

复现命令：

```bash
python showcase/transformer-explainer/generate.py
```
