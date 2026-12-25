# 样图 01：SCI 方法架构图（Bookend-12 莫兰迪纯矢量）

本案例演示 `scripts/sci_arch_kit.py` 的旗舰 `bookend-12` 布局：
- 纯白画布与纯白模块内底，四组低饱和度莫兰迪色带；
- 上排 `(a)(b)` 标题居顶、下排 `(c)(d)` 标题居底，中间 `B3 → C1` 冻结参数折线零遮挡；
- 12 个子框全部嵌入参数化科学微图元，按 180 mm 印刷宽度反推字号，零顶底冗余横幅。

复现命令：

```bash
python showcase/sci-risk-pipeline/generate.py
```
