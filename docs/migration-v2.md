# 从 v1 迁移到 FigCraft 2.0

在 v1 时期，仓库下分散了九个独立技能（`paper-figure`、`codex-figure-workflow`、`hand-svg-structure`、`parametric-diagram`、`data-figures-rerender`、`declarative-engine`、`game-arch-diagram`、`style-presets`、`visual-acceptance`），外加一份嵌套的上游 `diagram-design/SKILL.md`。用户安装一次会在客户端里多出九到十个互相重叠的入口。

从 **v2.0** 起，所有能力已合并进唯一旗舰技能 **`figcraft`**（位于 `skills/figcraft/`）。

## 旧能力在新版中的位置

| 旧技能名 | v2.0 对应模块 |
|---|---|
| `paper-figure` | `scripts/render.py`、`assets/catalog.json`、`references/data-plotting.md` |
| `codex-figure-workflow` | 融入 `SKILL.md` 与 `references/system-architecture.md` |
| `hand-svg-structure` | `scripts/probe_geometry.py`、`references/recreate-and-import.md` |
| `parametric-diagram` | `scripts/sci_arch_kit.py`、`scripts/system_arch.py` |
| `data-figures-rerender` | `references/data-plotting.md`（冻结数据保真规则） |
| `declarative-engine` | 网格与声明式布局原则并入 `references/system-architecture.md` |
| `game-arch-diagram` | 骑缝标题牌、左侧色条、六大碰撞检查并入 `scripts/system_arch.py` |
| `style-presets` | 升级为五套令牌（新增 `morandi` 与 `pastel`），位于 `scripts/core/style_presets.py` |
| `visual-acceptance` | 升级为 `scripts/export_and_lint.py`、`scripts/audit_figure.py` 与 `scripts/check_tiling.py` |

## 清理旧版已安装技能

仓库升级不会自动改动你本机已安装过的旧技能目录。如果之前装过 v1 的多个技能，建议先手动清理旧目录，再安装新版 `figcraft`：

```bash
# 使用 skills CLI 卸载旧条目（按你本机实际装过的名称删减）
npx skills remove -g paper-figure codex-figure-workflow hand-svg-structure \
  parametric-diagram data-figures-rerender declarative-engine \
  game-arch-diagram style-presets visual-acceptance diagram-design

# 重新安装唯一的 figcraft 技能
npx skills add 296711867/figcraft-skills -g
```

若之前是手动复制的，请检查 `~/.claude/skills/`、`~/.agents/skills/`、`~/.codex/skills/`、`~/.zcode/skills/` 和 `~/.gemini/config/skills/`，移除旧目录后复制新的 `skills/figcraft/` 即可。
