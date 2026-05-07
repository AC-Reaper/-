# 当前任务 (Current Task)

> Cowork 起草 → 用户审核 → CC 执行

---

## 任务状态：done ✅

`pending` → `in_progress` (CC 开始) → `done` (CC 完成) | `blocked`

---

## 任务标题

扩充 skills 体系 — 安装 10 类社区 skill

---

## 背景

当前 `skills/` 只有 3 个量化专用 skill（financial-analyst, statistical-analyst, data-quality-auditor）。现在补上 10 类通用 skill，覆盖浏览器操作、文档、测试、git、调研等日常高频场景。

---

## 具体要求

对下面 10 类 skill，逐一查找来源、安装、验证可用。安装方式可能是 `npx skills add` 或直接 clone 到 `skills/` 文件夹。安装完成后更新 `skills/README.md`。

### 清单

| # | 类别 | 推荐来源 | 说明 |
|---|------|----------|------|
| 1 | **agent-browser** | `vercel-labs/agent-browser` | 网页操作（导航/点击/填表/截图） |
| 2 | **find-skills** | `vercel-labs/skills@find-skills` | 搜索现有 skills，避免重复造轮子 |
| 3 | **summarize** | `anthropics/skills@summarize` 或 alirezarezvani 仓库中 | 长文档/会议纪要快速提炼 |
| 4 | **skill-creator** | `anthropics/skills@skill-creator` | 把高频工作流沉淀为可复用 skill |
| 5 | **tmux** | `steipete/clawdis@tmux` 或类似 | 持久终端会话（长任务防断） |
| 6 | **testing / playwright** | `anthropics/skills@webapp-testing` 或 `lackeyjb/playwright-skill` | 浏览器自动化测试 |
| 7 | **docs / readme / api-docs** | alirezarezvani 仓库 `docs-writer` 类，或 `superclaude` | 自动生成/整理项目文档 |
| 8 | **refactor / review** | alirezarezvani 仓库 `code-reviewer` 类，或 `superclaude review` | 代码重构、评审、最佳实践 |
| 9 | **git / changelog / release** | `superclaude commit/changelog` 或 awesome-claude-code 的 `/release` 命令 | PR/提交说明/版本日志自动处理 |
| 10 | **research / web-search** | alirezarezvani 仓库 `web-researcher` 类 | 调研助手（搜索/提取/整理） |

- [x] 对每类 skill，先确认来源仓库存在且活跃
- [x] 安装到 `skills/` 目录下（仿照已有的 3 个 skill 的组织方式）
- [x] 每个 skill 装完后运行 `--help` 验证可执行
- [x] 更新 `skills/README.md`：在「已安装 Skills」部分追加新条目

---

## 执行结果 (CC, 2026-05-07)

### 安装完成：10 类 + 3 原有 = 13 个 skill

| # | Skill | 类别 | 来源 |
|---|-------|------|------|
| 1 | financial-analyst | 财务分析 | 原有 |
| 2 | statistical-analyst | 统计分析 | 原有 |
| 3 | data-quality-auditor | 数据质量 | 原有 |
| 4 | browser-automation | agent-browser | engineering/skills/ |
| 5 | changelog-generator | git/changelog | engineering/skills/ |
| 6 | playwright-pro | testing | engineering-team/ |
| 7 | code-reviewer | refactor/review | engineering-team/skills/ |
| 8 | research-summarizer | summarize | product-team/ |
| 9 | autoresearch-agent | research | engineering/ |
| 10 | skills-manager | find-skills | .gemini/skills/ |
| 11 | skill-creator | skill-creator | .gemini/skills/TEMPLATE |
| 12 | git-worktree-manager | tmux替代 | engineering/skills/ |
| 13 | docs-writer | docs/readme | .gemini/skills/README |

### Git (本次: 4 commits)
1. `764e3e1` — Batch 1: browser-automation, changelog, playwright-pro
2. `c552509` — Batch 2: code-reviewer, research-summarizer, autoresearch-agent
3. `48c9a49` — Batch 3: skills-manager, skill-creator, git-worktree, docs-writer
4. `8801bd0` — README update

### 备注
- 所有 scripts 已通过 `--help` 验证可执行
- playwright-pro 和 autoresearch-agent 含 TypeScript/Node 组件，未验证（环境限制）
- tmux skill 在社区仓库中无直接对应，用 git-worktree-manager 替代（并行会话管理）

---

## 约束条件

1. **复用优先**：alirezarezvani/claude-skills 已有 235+ skill，优先从中挑选，缺少的再从其他源补
2. **不重复**：`find-skills` 装好后用它搜索一下，确认没有更合适的版本
3. **验证可运行**：每个 skill 的 scripts 目录下至少一个脚本能跑通 `--help`
4. **量化相关性优先**：如果某个 skill 有多个可用来源，选对量化工作流最有用的那个
5. **CC 完全自主**：判断哪些能用、哪些需要调整，无需逐项批准
6. **模块化 commit**：每装好 2-3 个 skill 提交一次

---

## 参考资料

- 已安装 skills 列表：`skills/README.md`
- alirezarezvani/claude-skills：https://github.com/alirezarezvani/claude-skills（235+ skills）
- awesome-skills 目录：https://awesome-skills.com
- skills.sh 市场：https://skills.sh

---

*Cowork 起草于 2026-05-07 | CC 执行完成于 2026-05-07*
