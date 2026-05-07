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
# # 03 — 回测分析 (Backtest Analysis)
#
# 目标：深入分析分层回测结果 —— 各组累计收益、多空月度收益、滚动 Sharpe。

# %%
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path.cwd().parent))

plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

INTERIM = Path('../data/interim')
MONTHS_PER_YEAR = 12
print(f'Data dir: {INTERIM.resolve()}')

# %%
# Load backtest results
group_df = pd.read_parquet(INTERIM / 'group_returns.parquet')
ls_df = pd.read_parquet(INTERIM / 'long_short_returns.parquet')
group_df.index = pd.to_datetime(group_df.index)
ls_df.index = pd.to_datetime(ls_df.index)

print(f'Group returns shape: {group_df.shape}')
print(f'Group columns: {group_df.columns.tolist()}')
print(f'head(3):\n{group_df.head(3)}')
print(f'\nLong-short shape: {ls_df.shape}')
print(f'head(3):\n{ls_df.head(3)}')

# %%
# Cumulative returns by group
cum_returns = (1 + group_df).cumprod()

fig, ax = plt.subplots(figsize=(14, 6))
colors = plt.cm.RdYlGn(np.linspace(0.15, 0.85, 5))
for i, col in enumerate(cum_returns.columns):
    ax.plot(cum_returns.index, cum_returns[col],
            color=colors[i], linewidth=1.5, label=col)
ax.axhline(y=1.0, color='gray', linestyle='--', linewidth=0.8, alpha=0.6)
ax.set_title('Cumulative Returns by Momentum Quintile')
ax.set_ylabel('Cumulative Return')
ax.legend(title='Group')
ax.grid(True, alpha=0.3)
fig.tight_layout()
plt.show()

print('Final cumulative returns:')
for col in cum_returns.columns:
    print(f'  {col}: {cum_returns[col].iloc[-1]:.2%}')

# %%
# Monthly long-short return bar chart
ls_returns = ls_df['long_short_return']

fig, ax = plt.subplots(figsize=(14, 5))
bar_colors = ['#D55E00' if v < 0 else '#009E73' for v in ls_returns.values]
ax.bar(ls_returns.index, ls_returns.values, color=bar_colors, alpha=0.7, width=20)
ax.axhline(y=0, color='#999999', linestyle='-', linewidth=0.8)
ax.axhline(y=ls_returns.mean(), color='#0072B2', linestyle='--', linewidth=1.5,
           label=f'Mean: {ls_returns.mean():.2%}')
ax.set_title('Monthly Long-Short Return (Q5 - Q1)')
ax.set_ylabel('Return')
ax.legend()
ax.grid(True, alpha=0.3, axis='y')
fig.tight_layout()
plt.show()

print(f'Total months: {len(ls_returns)}')
print(f'Positive months: {(ls_returns > 0).sum()} ({(ls_returns > 0).mean():.1%})')
print(f'Best month: {ls_returns.max():.2%} ({ls_returns.idxmax().date()})')
print(f'Worst month: {ls_returns.min():.2%} ({ls_returns.idxmin().date()})')

# %%
# Rolling Sharpe (6-month window)
window = 6
rolling_ann_ret = ls_returns.rolling(window).mean() * MONTHS_PER_YEAR
rolling_ann_vol = ls_returns.rolling(window).std() * np.sqrt(MONTHS_PER_YEAR)
rolling_sharpe = rolling_ann_ret / rolling_ann_vol

print(f'Rolling Sharpe (last 5):\n{rolling_sharpe.tail(5)}')

fig, ax = plt.subplots(figsize=(14, 4))
ax.plot(rolling_sharpe.index, rolling_sharpe.values, color='#0072B2', linewidth=1.5)
ax.axhline(y=0, color='#999999', linestyle='--', linewidth=0.8)
ax.fill_between(rolling_sharpe.index, 0, rolling_sharpe.values,
                where=(rolling_sharpe.values >= 0), color='#009E73', alpha=0.15)
ax.fill_between(rolling_sharpe.index, 0, rolling_sharpe.values,
                where=(rolling_sharpe.values < 0), color='#D55E00', alpha=0.15)
ax.set_title(f'Rolling {window}-Month Sharpe Ratio (Long-Short)')
ax.set_ylabel('Sharpe Ratio')
ax.grid(True, alpha=0.3)
fig.tight_layout()
plt.show()

# %%
# Performance summary table
def annualized_return(r):
    total = (1 + r).prod() - 1
    n_years = len(r) / MONTHS_PER_YEAR
    return (1 + total) ** (1 / n_years) - 1 if n_years > 0 else np.nan

def annualized_vol(r):
    return r.std() * np.sqrt(MONTHS_PER_YEAR)

def sharpe(r, rf=0.02):
    return (annualized_return(r) - rf) / annualized_vol(r) if annualized_vol(r) > 0 else np.nan

def max_dd(r):
    cum = (1 + r).cumprod()
    return abs((cum / cum.cummax() - 1).min())

summary = []
for col in group_df.columns:
    r = group_df[col].dropna()
    summary.append({
        'Group': col, 'Ann.Ret': annualized_return(r),
        'Ann.Vol': annualized_vol(r), 'Sharpe': sharpe(r),
        'MaxDD': max_dd(r), 'Cum.Ret': (1+r).prod()-1
    })

# Add long-short
r_ls = ls_df['long_short_return']
summary.append({'Group': 'LS', 'Ann.Ret': annualized_return(r_ls),
                'Ann.Vol': annualized_vol(r_ls), 'Sharpe': sharpe(r_ls),
                'MaxDD': max_dd(r_ls), 'Cum.Ret': (1+r_ls).prod()-1})

summary_df = pd.DataFrame(summary).set_index('Group')
print(summary_df.to_string(float_format=lambda x: f'{x:.2%}'))
