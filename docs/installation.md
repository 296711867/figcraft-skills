# 安装指南

FigCraft 2.0 把原有的九个碎片化技能收拢为一个自包含技能 `figcraft`。无论用哪种客户端，安装后只会注册这一个入口，不会在命令列表里塞进一堆重复项。

## 方式一：命令行一键安装（推荐）

需要 Node.js 环境：

```bash
# 交互式安装到当前项目或全局客户端
npx skills add 296711867/figcraft-skills

# 全局安装
npx skills add 296711867/figcraft-skills -g

# 仅列出仓库内可注册的技能（验证只包含 figcraft）
npx skills add 296711867/figcraft-skills --list
```

指定单个客户端安装示例：

```bash
npx skills add 296711867/figcraft-skills --skill figcraft -a codex -g -y
```

## 方式二：手动复制单个目录

克隆仓库后，只需复制 `skills/figcraft/` 这一个完整目录，不需要复制仓库根目录的其他文件。技能内的全部规范、脚本、模板和许可都在该目录内自包含。

| 客户端 | 项目级目录 | 全局目录 |
|---|---|---|
| Claude Code | `.claude/skills/figcraft/` | `~/.claude/skills/figcraft/` |
| Codex | `.agents/skills/figcraft/` | `~/.agents/skills/figcraft/` |
| Cursor | `.agents/skills/figcraft/` | `~/.agents/skills/figcraft/` |
| Antigravity | `.agents/skills/figcraft/` | `~/.gemini/config/skills/figcraft/` |
| ZCode | `.agents/skills/figcraft/` | `~/.zcode/skills/figcraft/` |

已习惯使用 `~/.codex/skills/` 的用户也可继续放在该目录。

## 方式三：零安装直接试用

只想先画一两张图看看效果，直接打开 [prompts/quick-start.md](../prompts/quick-start.md) 复制提示词粘贴给任意 AI 对话即可，无需安装任何文件或 Python 包。

## 可选 Python 依赖

仅生成可编辑 SVG 架构图时只需要 Python 3.10+ 标准库。运行统计图、几何探测与一键导出 PDF/PNG 时按需安装：

```bash
pip install -r skills/figcraft/requirements.txt
```

安装后跑一遍环境自检，确认依赖与字体可用：

```bash
python skills/figcraft/scripts/doctor.py
```
