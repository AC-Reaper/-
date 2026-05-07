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
# # 02 — 因子探索 (Factor Exploration)
#
# 目标：深入探索动量因子的分布特征、时间稳定性（自相关）、和截面特征。

# %%
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

sys.path.insert(0, str(Path.cwd().parent))

plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

INTERIM = Path('../data/interim')
print(f'Data dir: {INTERIM.resolve()}')

# %%
# Load factor data
factor = pd.read_parquet(INTERIM / 'momentum_factor.parquet')
factor['date'] = pd.to_datetime(factor['date'])

print(f'shape: {factor.shape}')
print(f'dtypes:\n{factor.dtypes}')
print(f'columns: {factor.columns.tolist()}')
print(f'head(3):\n{factor.head(3)}')
print(f'\ndate range: {factor["date"].min().date()} ~ {factor["date"].max().date()}')
print(f'dates: {factor["date"].nunique()}, stocks: {factor["code"].nunique()}')

# %%
# Raw momentum distribution (before winsorize)
raw = factor['momentum_raw']
print(f'momentum_raw — mean: {raw.mean():.4f}, std: {raw.std():.4f}')
print(f'min: {raw.min():.4f}, max: {raw.max():.4f}')
print(f'skew: {raw.skew():.4f}, kurt: {raw.kurtosis():.4f}')

fig, axes = plt.subplots(1, 3, figsize=(16, 5))

axes[0].hist(factor['momentum_raw'], bins=80, color='#0072B2', alpha=0.7, edgecolor='white')
axes[0].set_title('Raw Momentum')
axes[0].axvline(x=0, color='red', linestyle='--', linewidth=0.8)

axes[1].hist(factor['momentum_winsorized'], bins=80, color='#E69F00', alpha=0.7, edgecolor='white')
axes[1].set_title('Winsorized (1%/99%)')
axes[1].axvline(x=0, color='red', linestyle='--', linewidth=0.8)

axes[2].hist(factor['momentum_normalized'], bins=80, color='#D55E00', alpha=0.7, edgecolor='white')
axes[2].set_title('Normalized (Z-score)')
axes[2].axvline(x=0, color='red', linestyle='--', linewidth=0.8)

fig.tight_layout()
plt.show()

# %%
# Factor distribution by month (select 4 representative months)
dates = sorted(factor['date'].unique())
sample_dates = dates[::len(dates)//4][:4]

fig, axes = plt.subplots(1, 4, figsize=(18, 5), sharey=True)
for ax, d in zip(axes, sample_dates):
    subset = factor[factor['date'] == d]['momentum_normalized']
    ax.hist(subset, bins=40, color='#0072B2', alpha=0.7, edgecolor='white')
    ax.set_title(str(d.date()))
    ax.axvline(x=subset.mean(), color='red', linestyle='--', linewidth=0.8)
    print(f'{d.date()}: n={len(subset)}, mean={subset.mean():.3f}, std={subset.std():.3f}')

fig.suptitle('Factor Distribution Across Months (Normalized)', fontsize=14)
fig.tight_layout()
plt.show()

# %%
# Factor rank autocorrelation: how stable is the factor ranking month-to-month?
def monthly_rank_ic(factor_df):
    """Compute Spearman correlation of factor ranks between consecutive months."""
    dates = sorted(factor_df['date'].unique())
    results = []
    for i in range(len(dates) - 1):
        t0 = factor_df[factor_df['date'] == dates[i]][['code', 'momentum_normalized']]
        t1 = factor_df[factor_df['date'] == dates[i+1]][['code', 'momentum_normalized']]
        merged = t0.merge(t1, on='code', suffixes=('_0', '_1'))
        if len(merged) > 30:
            ic, _ = stats.spearmanr(merged['momentum_normalized_0'], merged['momentum_normalized_1'])
            results.append({'date': dates[i+1], 'autocorr': ic})
    return pd.DataFrame(results)

autocorr = monthly_rank_ic(factor)
print(f'shape: {autocorr.shape}')
print(f'Mean rank autocorrelation: {autocorr["autocorr"].mean():.4f}')
print(f'Std: {autocorr["autocorr"].std():.4f}')
print(f'head(5):\n{autocorr.head(5)}')

fig, ax = plt.subplots(figsize=(14, 4))
ax.bar(autocorr['date'], autocorr['autocorr'], color='#0072B2', alpha=0.7, width=20)
ax.axhline(y=autocorr['autocorr'].mean(), color='red', linestyle='--',
           label=f'Mean: {autocorr["autocorr"].mean():.3f}')
ax.set_title('Factor Rank Autocorrelation (Month-to-Month)')
ax.set_ylabel('Spearman Rho')
ax.legend()
ax.grid(True, alpha=0.3)
fig.tight_layout()
plt.show()

# %%
# Factor summary by month
monthly_summary = factor.groupby('date').agg(
    n_stocks=('code', 'count'),
    mean_raw=('momentum_raw', 'mean'),
    std_raw=('momentum_raw', 'std'),
    pct_positive=('momentum_raw', lambda x: (x > 0).mean()),
    p5=('momentum_raw', lambda x: x.quantile(0.05)),
    p95=('momentum_raw', lambda x: x.quantile(0.95)),
).reset_index()

print(f'shape: {monthly_summary.shape}')
print(f'dtypes:\n{monthly_summary.dtypes}')
print(f'tail(6):\n{monthly_summary.tail(6)}')

fig, ax = plt.subplots(figsize=(14, 4))
ax.plot(monthly_summary['date'], monthly_summary['mean_raw'],
        color='#0072B2', linewidth=1.5, label='Mean momentum')
ax.fill_between(monthly_summary['date'],
                monthly_summary['p5'], monthly_summary['p95'],
                alpha=0.2, color='#0072B2', label='5%-95% range')
ax.axhline(y=0, color='gray', linestyle='--', linewidth=0.8)
ax.set_title('Cross-Sectional Momentum Distribution Over Time')
ax.set_ylabel('Raw Momentum (6-month cumulative return)')
ax.legend()
ax.grid(True, alpha=0.3)
fig.tight_layout()
plt.show()
