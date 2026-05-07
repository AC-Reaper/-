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
# # 04 — IC 深度分析 (IC Deep Dive)
#
# 目标：深入分析动量因子的 IC 序列、IC 衰减、以及因子在不同市场环境下的表现。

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
OUTPUT = Path('../outputs')
print(f'Data dir: {INTERIM.resolve()}')

# %%
# Load data and compute forward returns
factor = pd.read_parquet(INTERIM / 'momentum_factor.parquet')
monthly = pd.read_parquet(INTERIM / 'monthly_returns.parquet')
factor['date'] = pd.to_datetime(factor['date'])
monthly['date'] = pd.to_datetime(monthly['date'])

monthly = monthly.sort_values(['code', 'date'])
for k in [1, 2, 3]:
    monthly[f'fwd_{k}m'] = monthly.groupby('code')['monthly_return'].shift(-k)
monthly_fwd = monthly[['code', 'date', 'fwd_1m', 'fwd_2m', 'fwd_3m']]

print(f'Factor: {factor.shape[0]} rows, {factor["date"].nunique()} dates')
print(f'Monthly: {monthly_fwd.shape[0]} rows')
print(f'monthly_fwd head(3):\n{monthly_fwd.head(3)}')

# %%
# Compute Rank IC for each horizon
def compute_ic(factor_df, monthly_fwd, fwd_col='fwd_1m', method='spearman'):
    merged = factor_df.merge(monthly_fwd, on=['code', 'date'], how='inner')
    merged = merged.dropna(subset=['momentum_normalized', fwd_col])
    ic_series = {}
    for date, g in merged.groupby('date'):
        if len(g) >= 30:
            if method == 'spearman':
                ic_series[date], _ = stats.spearmanr(g['momentum_normalized'], g[fwd_col])
            else:
                ic_series[date], _ = stats.pearsonr(g['momentum_normalized'], g[fwd_col])
    return pd.Series(ic_series)

ic_rank = {}
for k in [1, 2, 3]:
    ic_rank[k] = compute_ic(factor, monthly_fwd, f'fwd_{k}m', 'spearman')

print('Rank IC stats:')
for k, ic in ic_rank.items():
    ir = ic.mean() / ic.std() if ic.std() > 0 else np.nan
    print(f'  T+{k}: mean={ic.mean():.4f}, std={ic.std():.4f}, IR={ir:.4f}, win={(ic>0).mean():.1%}, n={len(ic)}')

# %%
# IC time series with cumulative mean
fig, axes = plt.subplots(3, 1, figsize=(14, 10), sharex=True)
wong_colors = ['#0072B2', '#E69F00', '#D55E00']

for ax, (k, ic), color in zip(axes, ic_rank.items(), wong_colors):
    ax.bar(ic.index, ic.values, color=color, alpha=0.6, width=20)
    cum_mean = ic.expanding().mean()
    ax.plot(ic.index, cum_mean.values, color=color, linewidth=2,
            label=f'Cum.Mean={ic.mean():.4f}')
    ax.axhline(y=0, color='#999999', linestyle='--', linewidth=0.8)
    ax.set_title(f'Rank IC: T+{k} month', fontsize=12)
    ax.set_ylabel('IC')
    ax.legend(fontsize=9)
    ax.grid(True, alpha=0.3)
    print(f'T+{k}: dates={len(ic)}, range={ic.index[0].date()} ~ {ic.index[-1].date()}')

axes[-1].set_xlabel('Date')
fig.tight_layout()
plt.show()

# %%
# IC decay visualization
decay_means = [ic_rank[k].mean() for k in [1, 2, 3]]
decay_stds = [ic_rank[k].std() for k in [1, 2, 3]]

fig, ax = plt.subplots(figsize=(8, 5))
x = [1, 2, 3]
ax.errorbar(x, decay_means, yerr=decay_stds, fmt='o-',
            color='#0072B2', linewidth=2, markersize=10, capsize=8, capthick=2)
ax.axhline(y=0, color='#999999', linestyle='--', linewidth=0.8)
ax.set_xticks(x)
ax.set_xticklabels(['T+1', 'T+2', 'T+3'])
ax.set_title('IC Decay: How Long Does Momentum Predict?', fontsize=13)
ax.set_ylabel('Rank IC (mean +/- 1 std)')
ax.grid(True, alpha=0.3)

for xi, m, s in zip(x, decay_means, decay_stds):
    ax.annotate(f'{m:.4f}', (xi, m), textcoords='offset points',
                xytext=(0, 15), ha='center', fontsize=11, fontweight='bold')

fig.tight_layout()
plt.show()

print('IC Decay:')
for i, k in enumerate([1, 2, 3]):
    print(f'  T+{k}: {decay_means[i]:.4f} +/- {decay_stds[i]:.4f}')

# %%
# IC heatmap: factor rank vs forward return rank over time
ic_dates = sorted(ic_rank[1].index)
print(f'IC dates: {len(ic_dates)}')
if len(ic_dates) >= 6:
    heatmap_data = pd.DataFrame({
        'T+1': ic_rank[1],
        'T+2': ic_rank[2].reindex(ic_rank[1].index),
        'T+3': ic_rank[3].reindex(ic_rank[1].index),
    })
    print(f'heatmap shape: {heatmap_data.shape}')
    print(f'head(5):\n{heatmap_data.head(5)}')

    fig, ax = plt.subplots(figsize=(8, max(6, len(heatmap_data)*0.4)))
    im = ax.imshow(heatmap_data.T.values, aspect='auto', cmap='RdYlGn',
                   vmin=-0.5, vmax=0.5)
    ax.set_yticks(range(3))
    ax.set_yticklabels(['T+1', 'T+2', 'T+3'])
    ax.set_xticks(range(0, len(heatmap_data), max(1, len(heatmap_data)//10)))
    ax.set_xticklabels([str(d.date()) for d in heatmap_data.index[::max(1, len(heatmap_data)//10)]])
    ax.set_title('IC Heatmap: Factor Rank IC Across Horizons', fontsize=13)
    plt.colorbar(im, ax=ax, label='Rank IC')
    fig.tight_layout()
    plt.show()
else:
    print('Not enough months for heatmap (need >= 6)')
