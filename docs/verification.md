# 验证记录与自动化质量门禁

FigCraft 2.0 把过去依赖人工经验的验收步骤固化成了可重复执行的自动化测试，同时坚持“机器检查通过不代替实际读图”的原则。

## 一、v2.0 自动化验收矩阵

在发布或改动代码后，运行以下四条命令完成全量体检：

```bash
python tools/check_distribution.py
python tools/check_links.py
python skills/figcraft/scripts/doctor.py
python skills/figcraft/scripts/check.py --full
```

覆盖范围：
- **单技能唯一性**：递归扫描全仓库，断言只存在 `skills/figcraft/SKILL.md` 一份入口。
- **独立目录自包含**：把 `skills/figcraft/` 单独复制到全新临时目录，校验零断链并完整跑通 `doctor.py` 与 `check.py`。
- **65 类图型目录**：45 类结构与通用图型规范加 20 类 Python 统计模板全部路径有效且 ID 唯一。
- **统计语义回归**：验证 ROC 并列分值合并、完美分类 AUC/AP、非有限值拒绝、写盘前 NaN 拦截、非法置信区间拦截、来源字段强制校验与灰度模式纯灰通道一致性。
- **20 类 × 4 套色板全量渲染**：覆盖 `morandi`、`nature`、`okabe-ito`、`grayscale`，确认混淆矩阵与相关矩阵输出纯矢量，无画布外裁切文本。
- **SCI 架构与系统图回归**：覆盖 `bookend-12`、`columns`、`two-row`、`layered` 四种布局、26 个纯矢量科学微图元、五套系统皮肤与六类碰撞检查。
- **静态 Linter 与 RenderAudit 篡改测试**：校验 `SVG003`（CairoSVG 居中 `tspan` 坑）、`SVG004`（原始 LaTeX 泄漏），以及图片改动后旧 `audit.json` 必须返回退出码 `2` 失效。

## 二、历史论文实战记录（v1 沿革）

v1 系列路线累计在以下真实投稿与项目场景完成验收并保留经典案例在 [showcase/legacy/](../showcase/legacy/)：

| 批次 | 图数 | 验收结果 | 说明 |
|---|---:|---|---|
| 期刊论文数据图重渲染 | 6 | 6/6 首轮通过 | 冻结表同源重绘，SVG + 600 dpi PNG |
| 期刊投稿全套配图（含图文摘要） | 8 | 8/8 首轮通过 | 统一色板与尺寸规范 |
| 学位论文架构图重绘 | 11 | 11/11 两轮通过 | 手写与声明式矢量重构 |
| 经典单图复刻（ECG 分类器、MLP） | 2 | 通过 | 见 `showcase/legacy/before_after_*.png` |
| 游戏系统架构与站点实战 | 2 | 通过 | 沉淀六大碰撞缺陷库与 [塔罗站案例](../showcase/legacy/pony-tarot/CASE.md) |
