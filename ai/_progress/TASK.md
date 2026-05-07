# 当前任务 (Current Task)

> Cowork 起草 → 用户审核 → CC 执行

---

## 任务状态：done ✅

`pending` → `in_progress` (CC 开始) → `done` (CC 完成) | `blocked`

---

## 任务标题

美股对照分析：动量 + 价值因子在 S&P 500 上的表现

---

## 背景

A 股回测显示动量因子呈反转效应（Rank IC -0.019），价值因子弱正显著（Rank IC +0.034）。但这是 A 股特有的现象，还是动量理论本身已经过时？需要对美股做同样的分析来回答这个问题。

科学逻辑：如果美股上动量 IC 为正，说明动量理论仍然成立，A 股反转是市场结构差异导致的（散户主导、涨跌停、卖空限制等）。如果美股也为负，说明理论本身可能在近三年失效了。

---

## 具体要求

### 模块 A：美股数据获取

在 `momentum-backtest/` 下新增美股数据模块，**复用**而非重写。

- [x] 创建 `src/data/fetch_us_data.py`
- [x] 用 `yfinance` 获取 S&P 500 成分股列表和过去 3 年日线数据
  - S&P 500 成分：`yfinance` 的 `^GSPC` 或 Wikipedia S&P 500 列表
- [x] 数据清洗：处理退市股票、缺失值、对齐 A 股回测期（2023-06 ~ 2026-05）
- [x] 保存到 `data/raw/sp500_daily.parquet`

### 模块 B：美股动量因子

**最大化复用**：`src/factors/momentum.py` 的核心逻辑不改，只换数据输入。

- [x] 创建 `src/factors/us_momentum.py` — import 现有 momentum 模块的计算函数，传入美股数据
- [x] 生成 `data/interim/us_momentum_factor.parquet`
- [x] 输出：Rank IC 均值、IR、Win Rate、分层回测多空收益

### 模块 C：美股价值因子

- [x] 获取 S&P 500 成分股的 Book Value / BPS 数据（yfinance 有 `bookValue` 字段）
- [x] 创建 `src/factors/us_value.py` — 复用 value 模块的计算逻辑
- [x] 生成 `data/interim/us_value_factor.parquet`
- [x] 输出：Rank IC 均值、IR、Win Rate、分层回测多空收益

### 模块 D：跨市场对比

- [x] 创建 `src/evaluation/cross_market_comparison.py`
- [x] 产出 4 张对比图：
  1. 动量 IC 时间序列：A 股 vs 美股（同一图，两条线）→ `outputs/cross_market_momentum_ic.png`
  2. 价值 IC 时间序列：A 股 vs 美股 → `outputs/cross_market_value_ic.png`
  3. 四因子汇总柱状图：A股动量/价值 + 美股动量/价值 的 IC 均值 → `outputs/cross_market_summary.png`
  4. 动量因子累计多空收益：A 股 vs 美股 → `outputs/cross_market_momentum_pnl.png`
- [x] 输出 `outputs/cross_market_comparison.csv`（汇总对比表）

### 模块 E：结论

- [x] 更新 `momentum-backtest/README.md`，在「核心发现」部分加入跨市场对比结论
- [x] 创建 `momentum-backtest/RESEARCH.md`，汇总 A 股 + 美股全部研究发现，回答核心问题：「动量理论过时了还是 A 股特殊？」

---

## 约束条件

1. **复用优先**：回测引擎、IC 分析、因子计算的核心逻辑不重写。美股模块 import 已有函数，只换数据输入。
2. **同口径对比**：回测期、分组方式、因子定义、绩效指标必须与 A 股完全一致
3. **yfinance API 备选**：如果 yfinance 限流，备选 yahooquery 或 Alpha Vantage
4. **CC 完全自主**
5. **模块化 commit**

---

## 参考资料

- yfinance 文档：https://pypi.org/project/yfinance/
- 现有代码：`momentum-backtest/src/factors/momentum.py`（可直接 import）
- 现有代码：`momentum-backtest/src/backtest/backtest_engine.py`（可直接复用）
- 知识星球：`知识星球/因子研究/因子投资基础概念.md`

---

## 执行结果 (CC, 2026-05-07)

| 因子 | A 股 IC | 美股 IC | 结论 |
|------|---------|---------|------|
| 动量 | -0.019 | **+0.035** | 动量在美国有效，A股反转是市场结构差异 |
| 价值 | +0.034 | **-0.078** | 价值在A股有效，美股成长股跑赢 |

**核心答案：动量理论没有过时。** 美股动量IC=+0.035, IR=+0.216, Win=66.7%, LS Sharpe=1.35。

### Git (3 commits)
1. `d04e82b` — feat: US data fetching (503 S&P 500 tickers)
2. `a95d6c5` — feat: US pipeline + cross-market comparison
3. `5133b51` — feat: RESEARCH.md + README update

---
*Cowork 起草于 2026-05-07 | CC 执行完成于 2026-05-07*
