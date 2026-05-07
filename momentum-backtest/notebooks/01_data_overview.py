# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.1
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # 01 — 数据概览 (Data Overview)
#
# 目标：了解 HS300 成分股日线数据的基本面貌 —— 股票数量随时间的变化、日收益分布、停牌情况。

# %%
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path.cwd().parent))

plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

DATA_RAW = Path('../data/raw')
print(f'Data dir: {DATA_RAW.resolve()}')

# %%
# Load daily data
daily = pd.read_parquet(DATA_RAW / 'hs300_daily.parquet')
daily['date'] = pd.to_datetime(daily['date'])

print(f'shape: {daily.shape}')
print(f'dtypes:\n{daily.dtypes}')
print(f'head(3):\n{daily.head(3)}')
print(f'\ndate range: {daily["date"].min().date()} ~ {daily["date"].max().date()}')
print(f'stocks: {daily["code"].nunique()}')

# %%
# Stock count over time
daily_count = daily.groupby('date').size()
print(f'shape: {daily_count.shape}')
print(f'head(5):\n{daily_count.head(5)}')

fig, ax = plt.subplots(figsize=(14, 4))
ax.plot(daily_count.index, daily_count.values, linewidth=0.8, color='#0072B2')
ax.set_title('Number of Trading Stocks per Day')
ax.set_ylabel('Stock Count')
ax.grid(True, alpha=0.3)
fig.tight_layout()
plt.show()

# %%
# Daily return distribution
daily['daily_return'] = daily.groupby('code')['close'].pct_change()
returns = daily['daily_return'].dropna()
returns_clean = returns[(returns > -0.5) & (returns < 0.5)]

print(f'Total daily returns: {len(returns):,}')
print(f'After outlier filter: {len(returns_clean):,}')
print(f'Mean: {returns_clean.mean():.4%}')
print(f'Std: {returns_clean.std():.4%}')
print(f'Skewness: {returns_clean.skew():.4f}')
print(f'Kurtosis: {returns_clean.kurtosis():.4f}')

fig, axes = plt.subplots(1, 2, figsize=(14, 5))
axes[0].hist(returns_clean, bins=100, color='#0072B2', alpha=0.7, edgecolor='white')
axes[0].set_title('Daily Return Distribution')
axes[0].set_xlabel('Return')
axes[0].axvline(x=0, color='red', linestyle='--', linewidth=0.8)

axes[1].hist(returns_clean, bins=200, range=(-0.1, 0.1), color='#D55E00', alpha=0.7, edgecolor='white')
axes[1].set_title('Daily Return (Zoom: -10% to +10%)')
axes[1].set_xlabel('Return')
axes[1].axvline(x=0, color='red', linestyle='--', linewidth=0.8)
fig.tight_layout()
plt.show()

# %%
# Suspension analysis
daily['suspended'] = daily['volume'] == 0
suspension_rate = daily.groupby('date')['suspended'].mean()

print(f'shape: {suspension_rate.shape}')
print(f'Avg suspension rate: {suspension_rate.mean():.2%}')
print(f'Max suspension rate: {suspension_rate.max():.2%} on {suspension_rate.idxmax().date()}')

fig, ax = plt.subplots(figsize=(14, 4))
ax.fill_between(suspension_rate.index, suspension_rate.values, alpha=0.5, color='#E69F00')
ax.set_title('Daily Suspension Rate (volume == 0)')
ax.set_ylabel('Suspension Rate')
ax.grid(True, alpha=0.3)
fig.tight_layout()
plt.show()

# %%
# Per-stock data completeness
stock_days = daily.groupby('code').size().describe()
print('Trading days per stock:')
print(stock_days)

fewest = daily.groupby('code').size().nsmallest(10)
print(f'\nStocks with fewest trading days:\n{fewest}')
