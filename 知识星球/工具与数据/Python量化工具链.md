# Python 量化工具链

> 收录日期：2026-05-06 | 随项目进展持续更新

---

## 数据获取

| 工具 | 类型 | 说明 |
|------|------|------|
| **Tushare** | 国内金融数据 | A股/基金/期货/宏观，需注册token |
| **Baostock** | 国内金融数据 | A股历史数据，免费无需注册 |
| **AKShare** | 国内金融数据 | 开源API，覆盖面广（A股/期货/外汇/宏观/另类） |
| **yfinance** | 海外金融数据 | Yahoo Finance 的非官方API |
| **Alpha Vantage** | 海外金融数据 | 免费API，有频率限制 |
| **Quandl** | 全球数据 | 丰富的数据集，部分收费 |

### 推荐组合
- **A股**：AKShare（最全面免费） + Baostock（稳定）
- **海外**：yfinance（入门够用）
- **另类数据**：自己爬（你有爬虫基础）

---

## 数据处理

| 库 | 用途 |
|------|------|
| **pandas** | 核心数据处理 |
| **numpy** | 数值计算 |
| **scipy** | 科学计算（统计检验、优化） |
| **statsmodels** | 计量经济学（回归、时间序列） |

---

## 技术分析

| 库 | 用途 |
|------|------|
| **TA-Lib** | 技术指标计算（SMA/MACD/RSI/布林带等） |
| **pandas-ta** | 纯Python实现的技术分析库 |

---

## 回测框架

| 框架 | 特点 | 适合场景 |
|------|------|----------|
| **Backtesting.py** | 轻量级，API简洁 | 快速原型验证 |
| **Backtrader** | 功能全面，社区活跃 | 中大型策略 |
| **Zipline-Reloaded** | Quantopian的遗产 | 学习回测概念 |
| **Qlib (微软)** | AI原生，内置因子挖掘+模型训练 | ML量化研究 |

### 我们项目的选择
- **学习阶段**：手写简单回测（理解底层逻辑）→ Backtesting.py（快速验证）
- **进阶阶段**：Backtrader（完整策略开发）
- **研究阶段**：Qlib（ML因子挖掘）

---

## 可视化

| 库 | 用途 |
|------|------|
| **matplotlib** | 基础图表 |
| **plotly** | 交互式图表 |
| **mplfinance** | 金融专用K线图 |

---

## 机器学习

| 库 | 用途 |
|------|------|
| **scikit-learn** | 经典ML算法 |
| **xgboost / lightgbm** | 树模型（量化中常用） |
| **pytorch / tensorflow** | 深度学习 |

---

## 环境管理

```bash
# 推荐：每个项目独立虚拟环境
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
pip install pandas numpy matplotlib yfinance akshare
```
