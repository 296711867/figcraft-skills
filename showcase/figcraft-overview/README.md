# 项目总览图：FigCraft 2.1 单技能全链路架构

本图由 FigCraft 自身矢量引擎直接生成，展示唯一技能入口 `skills/figcraft/SKILL.md` 如何把五类输入自动路由至四大纯矢量绘图引擎，并经过 `SVG001–SVG012` 静态检查与端口级 `RenderAudit v2` 输出可编辑 SVG、180 mm 矢量 PDF、600 dpi PNG 与 16:9 汇报稿。

复现命令：

```bash
python showcase/figcraft-overview/generate.py
```
