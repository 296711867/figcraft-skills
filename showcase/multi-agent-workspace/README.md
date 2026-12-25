# 样图 03：多智能体科研助手架构（一源多风格）

本案例演示 `scripts/system_arch.py` 的参数化分层架构与换肤能力：
- 骑缝式分组标题牌、语义浅底加左侧色条、执行顺序圆标、外侧专用反馈通道与白描边边标签；
- 同一份 [spec.json](spec.json) 零修改坐标直接产出 `pastel`（主预览）、`academic` 与 `tech` 三款成图，全部通过六类碰撞检测与静态 Linter。

复现命令：

```bash
python showcase/multi-agent-workspace/generate.py
```
