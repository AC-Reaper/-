"""
Module: regime_analysis.py
Description: 市场状态分析 —— 将回测期按HS300走势分为上涨/下跌/震荡，
             分别计算多空组合在各状态下的表现
Created: 2026-05-07
"""

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

matplotlib.use("Agg")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
OUTPUT_DIR = PROJECT_ROOT / "outputs"

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load monthly returns (for market proxy), long-short returns, and factor."""
    monthly = pd.read_parquet(INTERIM_DIR / "monthly_returns.parquet")
    ls_df = pd.read_parquet(INTERIM_DIR / "long_short_returns.parquet")
    factor = pd.read_parquet(INTERIM_DIR / "momentum_factor.parquet")

    monthly["date"] = pd.to_datetime(monthly["date"])
    ls_df.index = pd.to_datetime(ls_df.index)
    factor["date"] = pd.to_datetime(factor["date"])
    return monthly, ls_df, factor


def build_market_proxy(monthly: pd.DataFrame) -> pd.Series:
    """Build market proxy from equal-weight average of all stock monthly returns.

    用等权平均替代HS300指数，因为指数数据不易获取且等权更能代表策略实际基准。
    """
    market = monthly.groupby("date")["monthly_return"].mean().dropna()
    return market.rename("market_return")


def classify_regimes(market: pd.Series) -> pd.Series:
    """将每个月分类为上涨/下跌/震荡。

    用滚动6个月累计收益来判定市场状态：
    - 累计 > 10%: 上涨 (bull)
    - 累计 < -10%: 下跌 (bear)
    - 其他: 震荡 (ranging)

    Args:
        market: 月度市场收益序列

    Returns:
        Series indexed by date, values: 'up', 'down', 'ranging'
    """
    # Rolling 6-month cumulative return as trend indicator
    rolling_cum = market.rolling(6, min_periods=3).apply(
        lambda x: (1 + x).prod() - 1
    )

    regime = pd.Series("ranging", index=rolling_cum.index)
    regime[rolling_cum > 0.10] = "up"
    regime[rolling_cum < -0.10] = "down"

    return regime


def compute_regime_metrics(
    ls_returns: pd.Series, regime: pd.Series
) -> pd.DataFrame:
    """计算各市场状态下多空组合的绩效指标。

    Returns:
        DataFrame with regime as index, columns: months, ann_return, ann_vol, sharpe, cum_return
    """
    results = []
    for name in ["up", "down", "ranging"]:
        mask = regime == name
        r = ls_returns.reindex(regime.index)[mask].dropna()
        if len(r) < 2:
            continue
        n_months = len(r)
        total_ret = (1 + r).prod() - 1
        n_years = n_months / 12
        ann_ret = (1 + total_ret) ** (1 / n_years) - 1 if n_years > 0 else np.nan
        ann_vol = r.std() * np.sqrt(12)
        sharpe = (ann_ret - 0.02) / ann_vol if ann_vol > 0 else np.nan
        results.append(
            {
                "regime": name,
                "n_months": n_months,
                "ann_return": ann_ret,
                "ann_vol": ann_vol,
                "sharpe": sharpe,
                "cum_return": total_ret,
                "win_rate": (r > 0).mean(),
            }
        )
    return pd.DataFrame(results).set_index("regime")


def plot_regime_curves(
    ls_returns: pd.Series,
    regime: pd.Series,
    market: pd.Series,
):
    """三张子图：市场走势 + 状态标记、各状态多空累计收益、分状态柱状图。"""
    fig = plt.figure(figsize=(16, 12))
    gs = fig.add_gridspec(3, 1, height_ratios=[1.5, 2, 2], hspace=0.3)

    # --- Top: Market trend with regime shading ---
    ax0 = fig.add_subplot(gs[0])
    cum_market = (1 + market).cumprod()
    ax0.plot(cum_market.index, cum_market.values, color="black", linewidth=1.5)
    ax0.set_title("HS300 Equal-Weight Proxy (Cumulative Return)", fontsize=12)

    # Color background by regime
    # Wong colorblind-friendly: green=up, orange-red=down, blue=ranging
    colors = {"up": "#009E73", "down": "#D55E00", "ranging": "#0072B2"}
    prev_regime = None
    start = regime.index[0]
    for date, r in regime.items():
        if r != prev_regime and prev_regime is not None:
            ax0.axvspan(start, date, alpha=0.12, color=colors[prev_regime])
            start = date
        prev_regime = r
    ax0.axvspan(start, regime.index[-1], alpha=0.12, color=colors[prev_regime])

    # Legend
    from matplotlib.patches import Patch
    legend_patches = [
        Patch(facecolor=colors["up"], alpha=0.3, label="Up"),
        Patch(facecolor=colors["down"], alpha=0.3, label="Down"),
        Patch(facecolor=colors["ranging"], alpha=0.3, label="Ranging"),
    ]
    ax0.legend(handles=legend_patches, loc="upper left")
    ax0.grid(True, alpha=0.3)

    # --- Middle: LS cumulative return by regime ---
    ax1 = fig.add_subplot(gs[1])
    for name, color, label in [
        ("up", "#009E73", "Bull"),
        ("down", "#D55E00", "Bear"),
        ("ranging", "#0072B2", "Ranging"),
    ]:
        mask = regime == name
        r_sub = ls_returns.reindex(regime.index)[mask].dropna()
        if len(r_sub) > 0:
            # 只画连续段
            cum = (1 + r_sub).cumprod()
            ax1.plot(cum.index, cum.values, color=color, linewidth=1.8, label=f"{label} ({len(r_sub)}m)")
    ax1.axhline(y=1.0, color="gray", linestyle="--", linewidth=0.8)
    ax1.set_title("Long-Short Cumulative Return by Market Regime", fontsize=12)
    ax1.legend(loc="upper left")
    ax1.grid(True, alpha=0.3)

    # --- Bottom: Monthly LS return colored by regime ---
    ax2 = fig.add_subplot(gs[2])
    aligned = ls_returns.reindex(regime.index)
    for name, color in colors.items():
        mask = regime == name
        ax2.bar(
            regime.index[mask], aligned[mask].values,
            color=color, alpha=0.6, width=20, label=name,
        )
    ax2.axhline(y=0, color="gray", linestyle="-", linewidth=0.8)
    ax2.set_title("Monthly Long-Short Return (Colored by Regime)", fontsize=12)
    ax2.set_ylabel("Return")
    ax2.legend(loc="upper left")
    ax2.grid(True, alpha=0.3, axis="y")

    path = OUTPUT_DIR / "regime_returns.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Saved: {path}")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading data...")
    monthly, ls_df, _factor = load_data()
    ls_returns = ls_df["long_short_return"]

    print("Building market proxy...")
    market = build_market_proxy(monthly)
    print(f"  Market: {len(market)} months, mean={market.mean():.4%}")

    print("Classifying regimes...")
    regime = classify_regimes(market)
    regime_counts = regime.value_counts()
    for r, c in regime_counts.items():
        print(f"  {r}: {c} months")

    print("\nComputing regime-specific metrics...")
    metrics = compute_regime_metrics(ls_returns, regime)
    for idx, row in metrics.iterrows():
        print(
            f"  {idx}: ann_ret={row['ann_return']:.2%}, "
            f"sharpe={row['sharpe']:.2f}, win={row['win_rate']:.1%}, "
            f"n={int(row['n_months'])}"
        )

    print("\nPlotting...")
    plot_regime_curves(ls_returns, regime, market)

    metrics.to_csv(OUTPUT_DIR / "regime_metrics.csv")
    print(f"Saved metrics to {OUTPUT_DIR}/regime_metrics.csv")


if __name__ == "__main__":
    main()
