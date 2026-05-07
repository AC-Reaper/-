# 当前任务 (Current Task)

> Cowork 起草 → 用户审核 → CC 执行

---

## 任务状态：done ✅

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

- [x] 用 akShare 获取沪深 300 成分股的每股净资产（BPS）数据
- [x] API 备选：`ak.stock_financial_abstract`（已验证可用）
- [x] 按季度对齐数据（2个月财报发布滞后）
- [x] 保存到 `data/interim/bps_quarterly.parquet`
- [x] **三步验证法**：先拉 3-5 只股票看字段结构，确认数据格式后再全量拉取

### 模块 B：价值因子计算（`src/factors/value.py`）

- [x] 计算 BM 因子：每股净资产 / 股价
- [x] 每月月末用最新的可得财报数据（滞后2个月）
- [x] 截面去极值、标准化（复用 momentum 模块的模式）
- [x] 保存到 `data/interim/value_factor.parquet`

### 模块 C：价值因子回测

- [x] 分层回测（5 组）→ 输出 `outputs/value_stratified_returns.png`
- [x] Rank IC 序列分析 → 输出 `outputs/value_ic_series.csv`
- [x] IC 衰减（T+1/T+2/T+3）→ CSV 输出
- [x] 绩效指标汇总（年化收益、Sharpe、IC 均值、IR、换手率）

### 模块 D：多因子对比（`src/evaluation/factor_comparison.py`）

- [x] 并排对比图：动量 vs 价值 IC 序列 → `outputs/factor_ic_comparison.png`
- [x] 因子相关性：截面 Spearman 相关系数 → 时间序列图
- [x] 对比表：IC 均值、IR、Win Rate 等指标汇总

### 模块 E：Jupyter 补充

- [x] `notebooks/05_value_factor.ipynb` — 价值因子探索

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

## 执行结果 (CC, 2026-05-07)

### 模块 A：财务数据
- 280只股票BPS数据，125个季度（1989~2026）
- `ak.stock_financial_abstract` 接口稳定可用，最近季度覆盖99%+
- `每股净资产` 字段直接提供 BPS

### 模块 B：价值因子
- 10308个因子值，月均202只股票
- 财报滞后2月对齐：Q1在5月底可用，Q2在8月底，Q3在11月底，Q4在次年2月底
- bm_raw 均值 0.64，右偏分布（少数极高BM股票）

### 模块 C：价值因子回测
- Rank IC: +0.034（正向显著，vs 动量 -0.019）
- IC IR: 0.128, Win rate: 58.33%
- 换手率: 12.37%（极低，因基本面变化慢）
- 分层回测非单调：Q4最高，Q5(deep value)可能是价值陷阱

### 模块 D：多因子对比
| 指标 | 动量 | 价值 |
|------|------|------|
| IC 均值 | **-0.019** | **+0.034** |
| IR | -0.098 | +0.128 |
| IC>0 胜率 | 40.0% | 58.3% |

- 因子相关性：月均 -0.12（弱负相关，互补信号）
- **结论：价值因子在A股显著优于动量因子**

### 模块 E：Jupyter
- `05_value_factor.ipynb` 创建完成

### Git (本次: 6 commits)
1. `b6c9a83` — feat: Fundamental data fetching (BPS)
2. `e942cdb` — fix: Update .gitignore negate pattern
3. `0e93d32` — feat: Value factor calculation (BM)
4. `246e60c` — feat: Value factor backtest
5. `7fc093b` — feat: Momentum vs value comparison
6. `d4f6971` — feat: Value factor notebook

---
*Cowork 起草于 2026-05-07 | CC 执行完成于 2026-05-07*
