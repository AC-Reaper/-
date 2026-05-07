# 当前任务 (Current Task)

> Cowork 起草 → 用户审核 → CC 执行

---

## 任务状态：pending

`pending` → `in_progress` (CC 开始) → `done` (CC 完成) | `blocked`

---

## 任务标题

momentum-backtest 第三步：添加价值因子，做多因子对比

---

## 背景

动量因子在 A 股被确认为反转效应。但一个因子不 work 不代表量化方法不 work——现在引入价值因子（BM Ratio，账面市值比），这是 Fama-French 三因子模型中最经典的因子之一。

两个目的：
1. 对比动量 vs 价值在 A 股的表现（哪个因子有效？）
2. 观测两个因子之间的相关性（它们是独立的信号还是说同样的东西？）

---

## 具体要求

### 模块 A：基本面数据获取（`src/data/fetch_fundamentals.py`）🆕

价值因子需要财报数据（每股净资产），这是不同于日线价格的新型数据源。

- [ ] 用 akShare 获取沪深 300 成分股的每股净资产（BPS）数据
  - API 备选：`ak.stock_financial_abstract` 或 `ak.stock_a_lg_indicator`（优先尝试这两个）
  - 如果 akShare 财务接口受限，备选：用 PB 比率反推 BPS = Price / PB_ratio
- [ ] 按季度对齐数据（财报每季度发布，用最新可得数据）
- [ ] 保存到 `data/interim/fundamentals.parquet`
- [ ] **三步验证法**：先拉 3-5 只股票看字段结构，确认数据格式后再全量拉取

### 模块 B：价值因子计算（`src/factors/value.py`）

- [ ] 计算 BM 因子：每股净资产 / 股价（越高越便宜，越"价值"）
- [ ] 每月月末用最新的可得财报数据（季度报告滞后约 1-2 个月，需要做数据对齐）
- [ ] 截面去极值、标准化（复用 momentum 模块的模式）
- [ ] 保存到 `data/interim/value_factor.parquet`

### 模块 C：价值因子回测

复用现有回测引擎，对价值因子做同样的分析：

- [ ] 分层回测（5 组）→ 输出 `outputs/value_stratified_returns.png`
- [ ] Rank IC 序列分析 → 输出 `outputs/value_ic_series.png`
- [ ] IC 衰减（T+1/T+2/T+3）→ CSV 输出
- [ ] 绩效指标汇总（年化收益、Sharpe、IC 均值、IR、换手率）

### 模块 D：多因子对比（`src/evaluation/factor_comparison.py`）

- [ ] 并排对比图：动量 vs 价值 IC 序列（同一张图，两条线）→ `outputs/factor_ic_comparison.png`
- [ ] 因子相关性：每月截面上，动量因子值与价值因子值的 Spearman 相关系数 → 时间序列图
- [ ] 对比表：两个因子的 IC 均值、IR、Win Rate、分层多空 Sharpe 等指标汇总

### 模块 E：Jupyter 补充

- [ ] `notebooks/05_value_factor.ipynb` — 价值因子探索（因子分布、因子自相关、与动量因子的散点图）

---

## 约束条件

1. **复用优先**：回测引擎、IC 分析、绩效评估代码已经存在，不要重写。新模块 import 已有代码即可。
2. **财务数据对齐**：这是价值因子的核心难点——财报有滞后，需要用"最新可得"数据而非"当期"数据。每月月末用该日期之前最新发布的财报数据，模拟真实可交易场景。
3. **CC 完全自主**：无需逐项批准。遇到 API 问题时先尝试备选方案（akShare 多接口 / PB 反推 / 换数据源）。
4. **模块化 commit**：每个模块完成后单独提交。
5. **notebook 规约**：cell 级输出 shape/dtypes/head。

---

## 参考资料

- 知识星球：`知识星球/因子研究/因子投资基础概念.md` — 价值因子定义
- Fama, E. F., & French, K. R. (1992). The Cross-Section of Expected Stock Returns. *Journal of Finance*.
- 现有代码：`momentum-backtest/src/backtest/backtest_engine.py`（可直接复用）
- 现有代码：`momentum-backtest/src/evaluation/ic_analysis.py`（可 import 复用）

---

*Cowork 起草于 2026-05-07 | 状态: 待用户审核*
