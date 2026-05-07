# Skills

> Skills 是 AI 执行特定任务的"操作手册"，被所有协作 AI 共享使用。
> 来源：[alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills)

---

## 已安装 Skills

### 1. financial-analyst（财务分析师）
财务比率分析、DCF 估值、预算方差分析、滚动预测。

```bash
python skills/financial-analyst/scripts/ratio_calculator.py --help      # 比率计算
python skills/financial-analyst/scripts/dcf_valuation.py --help         # DCF估值
python skills/financial-analyst/scripts/budget_variance_analyzer.py --help  # 方差分析
python skills/financial-analyst/scripts/forecast_builder.py --help      # 预测构建
```

**量化场景**：分析持仓公司的财务健康度，筛选基本面因子（ROE、利润率、杠杆率等）。

### 2. statistical-analyst（统计分析）
假设检验、A/B 测试、效应量、样本量计算。

```bash
python skills/statistical-analyst/scripts/hypothesis_tester.py --help           # 假设检验
python skills/statistical-analyst/scripts/confidence_interval.py --help         # 置信区间
python skills/statistical-analyst/scripts/sample_size_calculator.py --help      # 样本量
```

**量化场景**：因子 IC 显著性检验、策略收益是否显著优于基准、回测样本量规划。

### 3. data-quality-auditor（数据质量审计）
数据画像、缺失值分析、异常值检测。

```bash
python skills/data-quality-auditor/scripts/data_profiler.py --help              # 数据画像
python skills/data-quality-auditor/scripts/missing_value_analyzer.py --help     # 缺失值
python skills/data-quality-auditor/scripts/outlier_detector.py --help           # 异常值
```

**量化场景**：金融数据清洗——检测停牌缺失、前复权异常、极端波动率等。

---

## 目录结构

```
skills/
├── README.md
├── financial-analyst/        # 财务分析
│   ├── SKILL.md
│   ├── scripts/              # Python 脚本（stdlib 无外部依赖）
│   ├── references/           # 参考知识
│   └── assets/               # 模板和样例数据
├── statistical-analyst/      # 统计分析
│   ├── SKILL.md
│   ├── scripts/
│   └── references/
└── data-quality-auditor/     # 数据质量
    ├── SKILL.md
    ├── scripts/
    └── references/
```

## 已安装 Skills（续）

### 4. browser-automation（浏览器自动化）
网页操作自动化：反检测检查、表单填写、数据抓取。

```bash
python skills/browser-automation/scripts/anti_detection_checker.py --help    # 反检测审计
python skills/browser-automation/scripts/form_automation_builder.py --help   # 表单自动化
python skills/browser-automation/scripts/scraping_toolkit.py --help          # 爬虫工具
```

**量化场景**：自动化抓取财报数据、批量下载公告、监控网页数据更新。

### 5. changelog-generator（变更日志生成器）
从 git commit 自动生成 CHANGELOG，含 commit 规范检查。

```bash
python skills/changelog-generator/scripts/generate_changelog.py --help       # 生成CHANGELOG
python skills/changelog-generator/scripts/commit_linter.py --help            # Commit规范检查
```

**量化场景**：项目发布时自动生成版本日志，确保 commit 规范符合 RULES.md。

### 6. playwright-pro（浏览器测试工具包）
完整的前端测试解决方案：11 个子 skill，覆盖生成/执行/调试/迁移/覆盖率。

**子 skills**：`pw`（Playwright API）, `init`, `generate`, `fix`, `review`, `migrate`, `report`, `coverage`, `browserstack`, `testrail`

**量化场景**：量化 Dashboard/Web 应用的 E2E 测试，数据平台 UI 自动化验证。

### 7. code-reviewer（代码评审）
代码质量检查、PR 分析、评审报告生成。

```bash
python skills/code-reviewer/scripts/code_quality_checker.py --help           # 代码质量
python skills/code-reviewer/scripts/pr_analyzer.py --help                    # PR分析
python skills/code-reviewer/scripts/review_report_generator.py --help        # 评审报告
```

**量化场景**：回测代码逻辑审查、因子计算正确性验证、代码规范一致性。

### 8. research-summarizer（研究总结器）
论文摘要、引用提取、多格式输出。

```bash
python skills/research-summarizer/scripts/extract_citations.py --help        # 提取引用
python skills/research-summarizer/scripts/format_summary.py --help           # 格式化摘要
```

**量化场景**：快速提炼量化论文核心方法、因子定义、回测结果；自动生成文献综述。

### 9. autoresearch-agent（自主研究代理）
自主研究任务执行器：实验设置 → 运行 → 循环 → 结果记录。

**子 skills**：`setup`, `run`, `loop`, `status`, `resume`

**量化场景**：因子扫描、参数网格搜索、批量回测任务的自动化执行。

### 10. skills-manager（Skills 管理器）
Skills 生命周期管理：初始化/状态查看/运行/审查。

**子 skills**：`skills-init`, `skills-status`, `skills-run`, `skills-review`

### 11. skill-creator（Skill 创建器）
将重复工作流沉淀为可复用 skill 的模板和指南。

### 12. git-worktree-manager（Git 工作树管理）
并行 git worktree 创建和管理，支持多分支同时开发。

```bash
python skills/git-worktree-manager/scripts/worktree_manager.py --help        # 创建worktree
python skills/git-worktree-manager/scripts/worktree_cleanup.py --help        # 清理worktree
```

**量化场景**：同时运行多个回测参数组合（每个 worktree 独立运行），互不干扰。

### 13. docs-writer（文档生成器）
自动生成/整理项目 README、API 文档、模块说明。

---

## 技能总览

| # | Skill | 类别 | 量化场景 |
|---|-------|------|----------|
| 1 | financial-analyst | 财务分析 | 基本面因子（ROE/利润率/杠杆） |
| 2 | statistical-analyst | 统计分析 | IC显著性检验、策略收益检验 |
| 3 | data-quality-auditor | 数据质量 | 停牌缺失、复权异常、极端值检测 |
| 4 | browser-automation | 浏览器自动化 | 批量抓取财报/公告 |
| 5 | changelog-generator | Git/发布 | 自动生成CHANGELOG |
| 6 | playwright-pro | 测试 | Web应用E2E测试 |
| 7 | code-reviewer | 代码审查 | 回测逻辑审查 |
| 8 | research-summarizer | 文献总结 | 量化论文方法提炼 |
| 9 | autoresearch-agent | 自主研究 | 因子扫描/参数搜索自动化 |
| 10 | skills-manager | Skills管理 | Skills生命周期 |
| 11 | skill-creator | Skill创建 | 沉淀重复工作流 |
| 12 | git-worktree-manager | 并行开发 | 多参数回测并行运行 |
| 13 | docs-writer | 文档 | 自动生成项目文档 |

---

## 目录结构

```
skills/
├── README.md
├── financial-analyst/        # 财务分析
├── statistical-analyst/      # 统计分析
├── data-quality-auditor/     # 数据质量
├── browser-automation/       # 浏览器自动化
├── changelog-generator/      # 变更日志
├── playwright-pro/           # 浏览器测试工具包
├── code-reviewer/            # 代码评审
├── research-summarizer/      # 研究总结
├── autoresearch-agent/       # 自主研究代理
├── skills-manager/           # Skills管理器
├── skill-creator/            # Skill创建器
├── git-worktree-manager/     # Git工作树管理
└── docs-writer/              # 文档生成器
```

## 后续计划

- [x] 安装 10 类通用 skill（2026-05-07 完成，实际安装 10 类 + 3 原有 = 13 个）
- [ ] 自建量化专用 skill（因子回测报告生成、参数优化等）
- [ ] 对已安装 skill 做量化场景适配（自定义 references 和模板）
