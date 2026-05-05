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

## 后续计划

- [ ] 自建量化专用 skill（因子回测报告生成等）
- [ ] 按项目需要扩充其他 skills
