"""
Module: value_backtest.py
Description: 对价值因子执行完整的回测+IC分析（复用现有引擎）
Created: 2026-05-07
"""

import sys
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

matplotlib.use("Agg")

# Import from existing modules
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.backtest.backtest_engine import run_stratified_backtest  # noqa: E402
from src.evaluation.ic_analysis import (  # noqa: E402
    compute_forward_returns,
    compute_ic_decay,
    compute_ic_series,
    compute_ic_stats,
)

INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
MONTHS_PER_YEAR = 12

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def prepare_factor_df() -> pd.DataFrame:
    """Load value factor and rename column to match backtest engine expectation."""
    value = pd.read_parquet(INTERIM_DIR / "value_factor.parquet")
    value["date"] = pd.to_datetime(value["date"])
    # Backtest engine expects 'momentum_normalized' — we map BM to that
    return value.rename(columns={"bm_normalized": "momentum_normalized"})


def annualized_return(r: pd.Series) -> float:
    total = (1 + r).prod() - 1
    n_years = len(r) / MONTHS_PER_YEAR
    return (1 + total) ** (1 / n_years) - 1 if n_years > 0 else np.nan


def annualized_vol(r: pd.Series) -> float:
    return r.std() * np.sqrt(MONTHS_PER_YEAR)


def sharpe(r: pd.Series, rf: float = 0.02) -> float:
    a = annualized_return(r)
    v = annualized_vol(r)
    return (a - rf) / v if v > 0 else np.nan


def max_drawdown(r: pd.Series) -> float:
    cum = (1 + r).cumprod()
    return abs((cum / cum.cummax() - 1).min())


def plot_results(
    group_df: pd.DataFrame,
    ls_df: pd.DataFrame,
    ic_rank: pd.Series,
):
    """Generate value factor charts: stratified returns + IC series."""
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))

    # Left: Stratified returns bar chart
    avg = group_df.mean() * MONTHS_PER_YEAR
    colors = plt.cm.RdYlGn(np.linspace(0.15, 0.85, 5))
    bars = axes[0].bar(
        range(1, 6), avg.values, color=colors, edgecolor="white", linewidth=0.8,
    )
    for bar, val in zip(bars, avg.values):
        axes[0].text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.002 if val >= 0 else bar.get_height() - 0.008,
            f"{val:.2%}", ha="center", fontsize=10, fontweight="bold",
        )
    axes[0].axhline(y=0, color="gray", linestyle="-", linewidth=0.8)
    axes[0].set_title("Value Factor: Stratified Returns (Annualized)", fontsize=13)
    axes[0].set_xticks(range(1, 6))
    axes[0].set_xticklabels([f"Q{i}" for i in range(1, 6)])
    axes[0].set_ylabel("Annualized Return")
    axes[0].grid(True, alpha=0.3, axis="y")

    # Right: IC series
    axes[1].bar(ic_rank.index, ic_rank.values, color="#0072B2", alpha=0.6, width=20)
    cum_mean = ic_rank.expanding().mean()
    axes[1].plot(ic_rank.index, cum_mean.values, color="#0072B2", linewidth=2,
                 label=f"Cum.Mean={ic_rank.mean():.4f}")
    axes[1].axhline(y=0, color="gray", linestyle="--", linewidth=0.8)
    axes[1].set_title(f"Value Factor: Rank IC (mean={ic_rank.mean():.4f})", fontsize=13)
    axes[1].set_ylabel("IC")
    axes[1].legend(fontsize=9)
    axes[1].grid(True, alpha=0.3)

    fig.tight_layout()
    path = OUTPUT_DIR / "value_stratified_returns.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Saved: {path}")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # --- Backtest ---
    print("Running value factor backtest...")
    factor_df = prepare_factor_df()
    monthly_df = pd.read_parquet(INTERIM_DIR / "monthly_returns.parquet")
    monthly_df["date"] = pd.to_datetime(monthly_df["date"])

    group_df, ls_df, turnover_df = run_stratified_backtest(factor_df, monthly_df)

    ls_returns = ls_df["long_short_return"]
    print(f"  Period: {group_df.index[0].date()} ~ {group_df.index[-1].date()}")
    print(f"  Months: {len(group_df)}")
    print(f"  LS monthly return: {ls_returns.mean():.4%}")
    print(f"  Turnover: {turnover_df['turnover'].mean():.2%}")
    print(f"  LS Sharpe: {sharpe(ls_returns):.2f}")
    print(f"  LS MaxDD: {max_drawdown(ls_returns):.2%}")
    print("\n  Group avg monthly returns:")
    for col in group_df.columns:
        print(f"    {col}: {group_df[col].mean():.4%}")

    # --- IC Analysis ---
    print("\nRunning IC analysis...")
    monthly_fwd = compute_forward_returns(monthly_df, forward_periods=3)
    ic_rank = compute_ic_series(factor_df, monthly_fwd, forward_col="fwd_1m", method="spearman")
    stats = compute_ic_stats(ic_rank)
    print(f"  Rank IC mean: {stats['mean']:.4f}")
    print(f"  Rank IC IR: {stats['ir']:.4f}")
    print(f"  Win rate: {stats['win_rate']:.2%}")
    print(f"  N months: {stats['n_months']}")

    # IC decay
    decay = compute_ic_decay(factor_df, monthly_fwd)
    print("\n  IC Decay:")
    for horizon, row in decay.iterrows():
        print(f"    T+{horizon}: IC={row['mean']:.4f}, IR={row['ir']:.4f}")

    # --- Charts ---
    print("\nGenerating charts...")
    plot_results(group_df, ls_df, ic_rank)

    # --- Save ---
    group_df.to_csv(OUTPUT_DIR / "value_group_returns.csv")
    ls_df.to_csv(OUTPUT_DIR / "value_long_short.csv")
    ic_rank.to_csv(OUTPUT_DIR / "value_ic_series.csv")
    decay.to_csv(OUTPUT_DIR / "value_ic_decay.csv")
    print(f"Data saved to {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
