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
# # 05 — 价值因子探索 (Value Factor Exploration)
#
# 目标：深入探索价值因子（BM Ratio）的分布特征、稳定性、以及与动量因子的关系。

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
# Load value factor and momentum factor
value = pd.read_parquet(INTERIM / 'value_factor.parquet')
momentum = pd.read_parquet(INTERIM / 'momentum_factor.parquet')
value['date'] = pd.to_datetime(value['date'])
momentum['date'] = pd.to_datetime(momentum['date'])

print(f'Value factor shape: {value.shape}')
print(f'Value dtypes:\n{value.dtypes}')
print(f'Value head(3):\n{value.head(3)}')
print(f'\nValue date range: {value["date"].min().date()} ~ {value["date"].max().date()}')
print(f'Value stocks: {value["code"].nunique()}')
print(f'Momentum stocks: {momentum["code"].nunique()}')

# %%
# BM raw distribution (before processing)
raw = value['bm_raw']
print(f'bm_raw — mean: {raw.mean():.4f}, std: {raw.std():.4f}')
print(f'min: {raw.min():.4f}, max: {raw.max():.4f}')
print(f'skew: {raw.skew():.4f}, kurt: {raw.kurtosis():.4f}')
print(f'median: {raw.median():.4f}')

fig, axes = plt.subplots(1, 3, figsize=(16, 5))

axes[0].hist(value['bm_raw'], bins=100, color='#009E73', alpha=0.7, edgecolor='white')
axes[0].set_title('Raw BM Ratio')
axes[0].axvline(x=value['bm_raw'].median(), color='red', linestyle='--',
                label=f'Median={raw.median():.3f}')
axes[0].legend()

log_bm = np.log(value['bm_raw'].clip(lower=0.001))
axes[1].hist(log_bm, bins=100, color='#E69F00', alpha=0.7, edgecolor='white')
axes[1].set_title('Log BM Ratio')
axes[1].axvline(x=log_bm.median(), color='red', linestyle='--',
                label=f'Median={log_bm.median():.3f}')
axes[1].legend()

axes[2].hist(value['bm_normalized'], bins=80, color='#0072B2', alpha=0.7, edgecolor='white')
axes[2].set_title('Normalized BM (Z-score)')
axes[2].axvline(x=0, color='red', linestyle='--', linewidth=0.8)

fig.tight_layout()
plt.show()

# %%
# Factor rank autocorrelation (stability month-to-month)
dates = sorted(value['date'].unique())
autocorrs = []
for i in range(len(dates) - 1):
    t0 = value[value['date'] == dates[i]][['code', 'bm_normalized']]
    t1 = value[value['date'] == dates[i+1]][['code', 'bm_normalized']]
    merged = t0.merge(t1, on='code', suffixes=('_0', '_1'))
    if len(merged) > 30:
        ic, _ = stats.spearmanr(merged['bm_normalized_0'], merged['bm_normalized_1'])
        autocorrs.append({'date': dates[i+1], 'autocorr': ic})

autocorr = pd.DataFrame(autocorrs)
print(f'shape: {autocorr.shape}')
print(f'Mean rank autocorrelation: {autocorr["autocorr"].mean():.4f}')
print(f'Std: {autocorr["autocorr"].std():.4f}')
print(f'head(5):\n{autocorr.head(5)}')

fig, ax = plt.subplots(figsize=(14, 4))
ax.bar(autocorr['date'], autocorr['autocorr'], color='#009E73', alpha=0.7, width=20)
ax.axhline(y=autocorr['autocorr'].mean(), color='red', linestyle='--',
           label=f'Mean: {autocorr["autocorr"].mean():.3f}')
ax.set_title('Value Factor Rank Autocorrelation (Month-to-Month)')
ax.set_ylabel('Spearman Rho')
ax.legend()
ax.grid(True, alpha=0.3)
fig.tight_layout()
plt.show()

# %%
# Cross-sectional scatter: Momentum vs Value (3 representative months)
common = value.merge(momentum, on=['code', 'date'], how='inner', suffixes=('_v', '_m'))
print(f'Merged shape: {common.shape}')
print(f'merged head(3):\n{common.head(3)}')

sample_dates = sorted(common['date'].unique())[::len(common['date'].unique())//3][:3]

fig, axes = plt.subplots(1, 3, figsize=(18, 5.5))
for ax, d in zip(axes, sample_dates):
    subset = common[common['date'] == d]
    ax.scatter(subset['bm_normalized'], subset['momentum_normalized'],
               alpha=0.5, s=15, c='#0072B2', edgecolors='none')
    corr, _ = stats.spearmanr(subset['bm_normalized'], subset['momentum_normalized'])
    ax.set_title(f'{d.date()}\nSpearman r={corr:.3f}')
    ax.set_xlabel('Value (BM)')
    ax.set_ylabel('Momentum')
    ax.axhline(y=0, color='#999999', linestyle='--', linewidth=0.5)
    ax.axvline(x=0, color='#999999', linestyle='--', linewidth=0.5)
    ax.grid(True, alpha=0.3)
    print(f'{d.date()}: n={len(subset)}, corr={corr:.4f}')

fig.suptitle('Momentum vs Value: Cross-Sectional Scatter', fontsize=14)
fig.tight_layout()
plt.show()

# %%
# BM ratio over time
monthly_bm = value.groupby('date').agg(
    n=('code', 'count'),
    mean_bm=('bm_raw', 'mean'),
    median_bm=('bm_raw', 'median'),
    p25=('bm_raw', lambda x: x.quantile(0.25)),
    p75=('bm_raw', lambda x: x.quantile(0.75)),
).reset_index()

print(f'shape: {monthly_bm.shape}')
print(f'tail(6):\n{monthly_bm.tail(6)}')

fig, ax = plt.subplots(figsize=(14, 4))
ax.plot(monthly_bm['date'], monthly_bm['median_bm'], color='#009E73', linewidth=1.5,
        label='Median BM')
ax.fill_between(monthly_bm['date'], monthly_bm['p25'], monthly_bm['p75'],
                alpha=0.2, color='#009E73', label='25%-75% range')
ax.set_title('BM Ratio Over Time (Cross-Sectional Distribution)')
ax.set_ylabel('BM Ratio (BPS / Price)')
ax.legend()
ax.grid(True, alpha=0.3)
fig.tight_layout()
plt.show()
