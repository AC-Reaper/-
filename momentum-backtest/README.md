# momentum-backtest

## 目标

复刻经典动量因子（Momentum Factor）在 A 股市场的回测，验证多 AI 协作流程的同时，产出可复用的因子回测代码模板。

## 核心概念

- **动量因子 (Momentum Factor)**：过去表现好的股票在未来一段时间倾向于继续表现好，反之亦然（Jegadeesh & Titman, 1993）。在 A 股市场，动量效应是否存在一直有争议。
- **回测 (Backtesting)**：用历史数据模拟策略在过去的表现，是量化研究最基本的验证手段。
- **分层回测 (Stratified Backtest)**：按因子值将股票分为若干组，观察各组未来收益是否存在单调性——因子值越高，未来收益越好，说明因子有效。
- **多空组合 (Long-Short Portfolio)**：做多因子值最高的组，做空因子值最低的组，收益代表因子本身的纯 alpha（不考虑交易成本时）。

## 因子定义

动量 = 过去 6 个月（T-6 到 T-1，跳过最近 1 个月以避开短期反转效应）的累计收益，每月月末计算一次。

## 运行方法

### 1. 环境要求

- Python 3.10+
- 依赖：`pandas`, `numpy`, `matplotlib`, `akshare`, `scipy`

```bash
pip install pandas numpy matplotlib akshare scipy
```

### 2. 运行步骤

```bash
# 步骤1：获取数据
python src/data/fetch_data.py

# 步骤2：计算因子
python src/factors/momentum.py

# 步骤3：运行回测
python src/backtest/backtest_engine.py

# 步骤4：评估结果 & 生成图表
python src/evaluation/metrics.py
```

或一键运行：

```bash
python run_all.py
```

## 结果解读

运行完成后在 `outputs/` 目录下查看：

| 图表 | 说明 |
|------|------|
| `long_short_curve.png` | 多空组合累计收益曲线，向上倾斜表示动量因子有效 |
| `stratified_returns.png` | 5组分层收益对比，观察收益是否随因子值单调递增 |
| `ic_series.png` | Rank IC + Pearson IC 时间序列（含累计均值线） |
| `ic_decay.csv` | IC 衰减：因子对 T+1/T+2/T+3 月收益的预测力 |
| `param_sweep.png` | 不同形成期（3/6/9/12月）的 IC 均值对比 |
| `regime_returns.png` | 不同市场状态（上涨/下跌/震荡）下的多空表现 |
| `summary.md` | 绩效指标汇总（年化收益、波动率、Sharpe、最大回撤） |

### 回测结果摘要 (2023-06 ~ 2026-05)

| 指标 | 数值 |
|------|------|
| 多空年化收益 | -3.98% |
| Sharpe Ratio | -0.37 |
| Rank IC 均值 | -0.019 |
| IC IR | -0.098 |
| Win Rate (IC>0) | 40% |
| 月均换手率 | 58.57% |

### 核心发现

**A 股呈现反转效应（Reversal Effect），而非动量效应。**

- 分层回测中，低动量组（Q1）年化收益 22.31% > 高动量组（Q5）年化 19.00%
- Rank IC 均值为负（-0.019），IC>0 的月份仅占 40%
- 参数扫描显示：3/6/9/12 个月形成期下 IC 均未呈现正显著
- 因子换手率高达 59%，排名稳定性差

这与 Jegadeesh & Titman (1993) 在美国市场发现的动量效应形成对比，但与 A 股文献中「短期反转、中长期动量偏弱」的结论一致。

### 跨市场对比：A 股 vs 美股 (S&P 500)

| 因子 | A 股 IC | 美股 IC | 结论 |
|------|---------|---------|------|
| 动量 | **-0.019** (反转) | **+0.035** (动量) | 动量在美国有效！A 股反转是市场结构差异 |
| 价值 | **+0.034** (价值) | **-0.078** (成长) | 价值在 A 股有效，美股成长股跑赢 |

**核心发现**：动量理论没有过时。美股上动量因子 Rank IC 显著为正（+0.035），IR +0.216，多空 Sharpe 1.35。A 股的反转效应源于市场结构差异（散户主导、涨跌停限制、做空受限）。详见 [RESEARCH.md](RESEARCH.md)。

## 项目结构

```
momentum-backtest/
├── README.md
├── data/raw/           # 原始数据（git ignore）
├── notebooks/          # Jupyter 探索性分析
├── src/
│   ├── data/           # 数据获取 & 清洗
│   ├── factors/        # 因子计算
│   ├── backtest/       # 回测引擎
│   ├── evaluation/     # 绩效评估
│   └── utils/          # 工具函数
├── outputs/            # 回测结果、图表
└── tests/              # 单元测试
```

## 参考资料

- Jegadeesh, N., & Titman, S. (1993). Returns to Buying Winners and Selling Losers: Implications for Stock Market Efficiency. *Journal of Finance*, 48(1), 65-91.
- 知识星球/因子研究/因子投资基础概念.md
- 知识星球/工具与数据/Python量化工具链.md
