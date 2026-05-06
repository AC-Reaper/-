# 当前任务 (Current Task)

> Cowork 起草 → 用户审核 → CC 执行

---

## 任务状态：pending

`pending` → `in_progress` (CC 开始) → `done` (CC 完成) | `blocked`

---

## 任务标题

momentum-backtest 精进：IC 分析、notebook 化、因子深度诊断

---

## 背景

第一个版本验证了 A 股在回测期内呈反转效应而非动量效应。但只做了基础分层回测，量化研究的深度远远不够。本次精进有两个目的：

1. **研究层面**：补上因子研究中缺失的关键分析（IC 分析、因子衰减、子区间表现）
2. **流程层面**：检验新规则（CC 自主权、Jupyter notebook 产出、三步验证数据处理法）是否生效

---

## 具体要求

### 模块 A：IC 分析（`src/evaluation/ic_analysis.py`）

IC（Information Coefficient）是因子研究最核心的指标，衡量因子值与未来收益的相关性。

- [ ] **Rank IC**：每月截面上，因子值与下月收益的 Spearman 秩相关系数
- [ ] **Pearson IC**：同上，用 Pearson 相关系数
- [ ] **IC 序列统计**：IC 均值、IC 标准差、IR (IC均值/IC标准差)、IC>0 的月份占比
- [ ] **IC 衰减曲线**：因子值与 T+1, T+2, T+3 月收益的 IC，观察预测力能持续多久
- [ ] 输出 `outputs/ic_series.png`（IC 时间序列图，含累计均值线）

### 模块 B：Jupyter Notebook（`notebooks/`）🆕 新规则检验

CC 须创建以下 `.ipynb` 文件，每个 cell 输出 shape/字段/样本值，方便用户交互式探索：

- [ ] `notebooks/01_data_overview.ipynb` — 数据概览：股票数量时间序列、日收益分布、停牌分析
- [ ] `notebooks/02_factor_exploration.ipynb` — 因子探索：因子分布（每月直方图）、因子自相关性、行业分布（如有行业数据）
- [ ] `notebooks/03_backtest_analysis.ipynb` — 回测分析：各组累计收益曲线、多空收益月度柱状图、滚动 Sharpe
- [ ] `notebooks/04_ic_deep_dive.ipynb` — IC 深度分析：IC 序列、IC 衰减、IC 热力图（如有足够月数）

### 模块 C：子区间分析（`src/evaluation/regime_analysis.py`）

- [ ] 将回测期按沪深 300 走势分为：上涨期、下跌期、震荡期
- [ ] 分别计算三个子区间的多空收益和 Sharpe
- [ ] 输出 `outputs/regime_returns.png`（三个子区间的多空累计收益曲线叠加）

### 模块 D：因子改进实验（`src/factors/` 扩展）

- [ ] 尝试调整动量参数：形成期分别用 3、6、9、12 个月，对比 IC
- [ ] 输出 `outputs/param_sweep.png`（不同形成期下的 IC 均值对比柱状图）

### 模块 E：完善现有代码

- [ ] 回测引擎中加入换手率（Turnover）统计
- [ ] README.md 补充 IC 分析的结果说明
- [ ] 如项目级 `.gitignore` 仍误拦 `src/data/`，修正

---

## 约束条件

1. **CC 自主权新规**：你有完全自主权。git commit、文件操作、pip install、网络请求等无需逐项批准。遇到需求模糊时才暂停询问。
2. **Jupyter 新规**：notebook 必须真实可运行。每个 cell 输出 `df.shape`、`df.dtypes`、`df.head(3)` 中的至少两项。
3. **三步验证法**：处理数据前先取小样本验证逻辑，跑通后再全量。详见 `知识星球/工具与数据/数据处理最佳实践.md`
4. **每个模块单独 commit**：模块完成即提交，不要等全部做完再批量提交。
5. **遇到 API 问题时**：先尝试备选数据源（Sina → East Money → Yahoo Finance），不行再报告。

---

## 参考资料

- 知识星球：`知识星球/因子研究/因子投资基础概念.md` — IC/IR 概念
- 知识星球：`知识星球/工具与数据/数据处理最佳实践.md` — 三步验证法
- 知识星球：`知识星球/工具与数据/Python量化工具链.md` — 工具速查
- 现有代码：`momentum-backtest/src/` 中的模块可在 notebook 中直接 import

---

*Cowork 起草于 2026-05-07 | 状态: 待用户审核*
