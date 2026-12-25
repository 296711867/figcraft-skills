# 机制图解与概念原理图规范（Editorial Explainer 与 Sketchnote）

面向**没读过论文原文的读者**，目标是让对方在 30 秒内顺着一张图看懂方法从输入到输出的完整机制。适合放进仓库 README 首屏、技术博客、组会导读、教学讲义和论文方法导览。

> **与 SCI 莫兰迪投稿图的边界**
> 投稿正文 `Figure 1` 依赖正文与图注共同阅读，遵循 [sci-architecture.md](sci-architecture.md)（禁止顶标题与底总结条，严格白底莫兰迪）。机制图解需要脱离正文独立阅读，因此允许清晰主标题、语义图例、具体运行例句和底部核心对比条。两者共享同一套数学事实与矢量图元，绝不混用规则。

## 一、一条好机制图解的五个要素

1. **三尺度阅读层次**：
   - **3 秒看主干**：从入口到输出的高层塔结构与颜色角色一眼明确（例如 Encoder 蓝、Decoder 紫、Cross-Attention 橙、输入输出绿、归一化淡黄）。
   - **10 秒看关键差异**：颜色严格绑定计算角色，箭头线型和图例直接解码信息流向，块内自带微图元呈现内部形态（因果下三角掩码、非方形交叉注意力、多层感知机节点图）。
   - **30 秒看清运行细节**：用一个具体例子走通全图（例如源序列 `the cat sat on the mat` 配合法语前缀 `<bos> le` 预测下一词 `chat 0.62`），同时保证前后记号体系一致、概率和为 1。
2. **块内解剖而不是空心方框**：模块外部写清名称，内部嵌入参数化矢量微图元（36 个科学微图元中的 `position_encoding`、`qkv_projection`、`causal_attention`、`cross_attention`、`mlp_network`、`embedding_memory`、`probability_bars`、`probability_table`、`recurrent_chain`、`parallel_attention`）。
3. **残差与端口零歧义**：残差绕行线走独立通道汇入 `⊕` 节点后再送入 `LayerNorm`（避免把 `⊕` 和 `Add & Norm` 画成二次相加）；Cross-Attention 明确区分来自 Decoder 的 `Q` 端口与来自 Encoder Memory 的 `K / V` 端口。
4. **数值计算可验证**：凡展示注意力分数、Softmax 权重或概率分布，所有矩阵与柱图表格必须源自同一组真实或显式声明的教学数值（矩阵每行和为 1，因果掩码上三角严格为 0，示意数值必须注明 `Illustrative values`）。
5. **印刷级字号与零错字**：默认采用 `1440 px` 画布对应 `180 mm` 双栏导出，开启 `--strict-font-floor` 确保全图每一处可见文字在印刷尺寸下均不小于 `6.0 pt`，绝不缩小字号塞内容。

## 二、纯矢量快速出图（默认首选）

通过 `scripts/explainer_kit.py` 直接生成可编辑 SVG、180 mm 纯矢量 PDF 与高清 PNG，内置科学数值检查与端口级拓扑校验：

```bash
# 1. 双塔总览型（encoder-decoder，例如 Transformer 机制总览）
python scripts/explainer_kit.py --self-test --layout encoder-decoder --out figure-output/transformer

# 2. 分步推导型（mechanism-flow，实时计算 QK^T/sqrt(d_k) 与 Softmax，支持 editorial / sketchnote 两套色板）
python scripts/explainer_kit.py --self-test --layout mechanism-flow --theme sketchnote --out figure-output/attention

# 3. 使用自定义 JSON 规格文件生成
python scripts/explainer_kit.py --spec examples/specs/transformer-explainer.json --out figure-output/my-explainer
```

自定义任务可以以 [../examples/specs/transformer-explainer.json](../examples/specs/transformer-explainer.json) 或 [../examples/specs/attention-mechanism.json](../examples/specs/attention-mechanism.json) 为模板，直接替换论文的模块层数、运行例句、权重矩阵和对比结论，或者导入 `scripts/core/glyphs.py` 与 `scripts/core/style_presets.py` 中的 `EXPLAINER_COLORS` 编写定制 SVG 脚本。

## 三、温暖手抄报风（Sketchnote）双轨用法

当用户需要课堂讲义、科普传播或温暖笔记风格（明亮浅米白底 `#FFF9EE`，禁止发黄做旧牛皮纸和脏污暗角）时，按精度需求二选一：

1. **可编辑纯矢量手记版（推荐）**：调用 `explainer_kit.py --layout mechanism-flow --theme sketchnote`，保留虚线底框、编号圆点、具体例句和底部归纳链，同时保证每个矩阵数字与公式 100% 精确可编辑。
2. **手绘氛围混合版（仅在需要插画感比喻时）**：用结构化生图提示词生成无字或极少字的温暖手绘氛围图（例如聚光灯、放大镜、便利贴笔触），绝不让生图模型直接手画密集公式和概率数字；精确矩阵、公式与标签由矢量层叠加，交付时如实标记为 `hybrid-vector`。

### 结构化氛围提示词要点（仅限混合/概念插画场景）

- **画布与底色**：明亮浅米白 `#FFF9EE` 或纯白 `#FFFFFF`，拒绝旧羊皮纸、暗角和 3D 塑料渲染。
- **信息占比**：主体图解占画面 `75%–85%`，不留空旷白边。
- **色彩上限**：黑灰主线配 1 至 2 种高区分度强调色（如深蓝 `#2C5F8A`、珊瑚橙 `#C85A42`、橄榄绿 `#526B46`）。
- **返修约束**：局部修改时按 `Keep`（保留拓扑与色彩语义）/ `Change`（仅改指定区域）/ `Avoid`（明确避免上次缺陷）三段下达指令，不笼统要求“更高级”。
