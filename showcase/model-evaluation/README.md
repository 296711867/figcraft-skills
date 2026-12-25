# 样图 02：四联模型评估图（180 mm · 600 dpi · 纯矢量）

本案例演示 `scripts/render.py` 的多面板科研统计绘图能力：
- 四个子图全部来自同一份冻结预测数据 [data/predictions.json](data/predictions.json)（合成基准，seed=20261225，N=400）；
- 采用 `morandi` 出版色板与 `--title-mode auto`（隐藏冗余总标题，保留左对齐 `(a)–(d)` 面板标签）；
- 混淆矩阵采用纯矢量矩形和矢量色条，SVG 与 PDF 均无内嵌栅格图像。

复现命令：

```bash
python showcase/model-evaluation/generate.py
```
