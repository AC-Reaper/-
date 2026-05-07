"""
Module: factor_comparison.py
Description: 动量因子 vs 价值因子全方位对比
Created: 2026-05-07
"""

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

matplotlib.use("Agg")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
MONTHS_PER_YEAR = 12

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def compute_monthly_ic(
    factor_df: pd.DataFrame,
    monthly_fwd: pd.DataFrame,
    factor_col: str,
) -> pd.Series:
    """Compute monthly Rank IC for a given factor."""
    merged = factor_df.merge(monthly_fwd, on=["code", "date"], how="inner")
    merged = merged.dropna(subset=[factor_col, "fwd_1m"])

    records = {}
    for date, g in merged.groupby("date"):
        if len(g) >= 30:
            ic, _ = stats.spearmanr(g[factor_col], g["fwd_1m"])
            records[date] = ic
    return pd.Series(records)


def compute_factor_correlation(
    mom_df: pd.DataFrame,
    val_df: pd.DataFrame,
) -> pd.Series:
    """Compute cross-sectional Spearman correlation between momentum and value factors."""
    merged = mom_df.merge(val_df, on=["code", "date"], how="inner")
    merged = merged.dropna(subset=["momentum_normalized", "bm_normalized"])

    records = {}
    for date, g in merged.groupby("date"):
        if len(g) >= 30:
            corr, _ = stats.spearmanr(g["momentum_normalized"], g["bm_normalized"])
            records[date] = corr
    return pd.Series(records)


def build_comparison_table(
    mom_ic: pd.Series,
    val_ic: pd.Series,
    mom_stats: dict,
    val_stats: dict,
    factor_corr: pd.Series,
) -> pd.DataFrame:
    """Build comparison summary table."""
    mom_ic_mean = mom_ic.mean()
    val_ic_mean = val_ic.mean()
    mom_ir = mom_ic_mean / mom_ic.std() if mom_ic.std() > 0 else np.nan
    val_ir = val_ic_mean / val_ic.std() if val_ic.std() > 0 else np.nan

    return pd.DataFrame(
        {
            "指标": ["IC 均值", "IC 标准差", "IR", "IC>0 胜率", "因子相关性均值"],
            "动量 (Momentum)": [
                f"{mom_ic_mean:.4f}",
                f"{mom_ic.std():.4f}",
                f"{mom_ir:.4f}",
                f"{(mom_ic > 0).mean():.1%}",
                "—",
            ],
            "价值 (Value)": [
                f"{val_ic_mean:.4f}",
                f"{val_ic.std():.4f}",
                f"{val_ir:.4f}",
                f"{(val_ic > 0).mean():.1%}",
                "—",
            ],
            "备注": [
                "正值=因子有效",
                "越小越稳定",
                "|IR|>0.5 较理想",
                ">50% 表示正向居多",
                f"{factor_corr.mean():.4f} (月均)",
            ],
        }
    )


def plot_comparison(
    mom_ic: pd.Series,
    val_ic: pd.Series,
    factor_corr: pd.Series,
):
    """Generate side-by-side comparison charts."""
    fig = plt.figure(figsize=(16, 14))
    gs = fig.add_gridspec(3, 1, hspace=0.35)

    # --- Top: IC series comparison ---
    ax0 = fig.add_subplot(gs[0])
    # Align dates for comparison
    common_dates = mom_ic.index.intersection(val_ic.index)
    ax0.plot(common_dates, mom_ic[common_dates].values, color="#d7191c",
             linewidth=1.5, marker="o", markersize=4, label=f"Momentum (mean={mom_ic.mean():.4f})")
    ax0.plot(common_dates, val_ic[common_dates].values, color="#1a9641",
             linewidth=1.5, marker="s", markersize=4, label=f"Value (mean={val_ic.mean():.4f})")
    ax0.axhline(y=0, color="gray", linestyle="--", linewidth=0.8)
    ax0.set_title("Rank IC Comparison: Momentum vs Value", fontsize=13)
    ax0.set_ylabel("Rank IC (Spearman)")
    ax0.legend(fontsize=10)
    ax0.grid(True, alpha=0.3)

    # --- Middle: Cumulative mean IC ---
    ax1 = fig.add_subplot(gs[1])
    ax1.plot(common_dates, mom_ic[common_dates].expanding().mean().values,
             color="#d7191c", linewidth=2, label=f"Momentum")
    ax1.plot(common_dates, val_ic[common_dates].expanding().mean().values,
             color="#1a9641", linewidth=2, label=f"Value")
    ax1.axhline(y=0, color="gray", linestyle="--", linewidth=0.8)
    ax1.set_title("Cumulative Mean IC", fontsize=13)
    ax1.set_ylabel("Cumulative Mean IC")
    ax1.legend(fontsize=10)
    ax1.grid(True, alpha=0.3)

    # --- Bottom: Factor correlation ---
    ax2 = fig.add_subplot(gs[2])
    ax2.bar(factor_corr.index, factor_corr.values, color="#2c7bb6", alpha=0.6, width=20)
    ax2.axhline(y=0, color="gray", linestyle="--", linewidth=0.8)
    ax2.axhline(y=factor_corr.mean(), color="#2c7bb6", linestyle="--", linewidth=1.5,
                label=f"Mean={factor_corr.mean():.4f}")
    ax2.set_title("Cross-Sectional Factor Correlation (Momentum vs Value)", fontsize=13)
    ax2.set_ylabel("Spearman Rho")
    ax2.legend(fontsize=10)
    ax2.grid(True, alpha=0.3)

    path = OUTPUT_DIR / "factor_ic_comparison.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Saved: {path}")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Load data
    mom = pd.read_parquet(INTERIM_DIR / "momentum_factor.parquet")
    val = pd.read_parquet(INTERIM_DIR / "value_factor.parquet")
    monthly = pd.read_parquet(INTERIM_DIR / "monthly_returns.parquet")

    mom["date"] = pd.to_datetime(mom["date"])
    val["date"] = pd.to_datetime(val["date"])
    monthly["date"] = pd.to_datetime(monthly["date"])

    # Forward returns
    monthly = monthly.sort_values(["code", "date"])
    monthly["fwd_1m"] = monthly.groupby("code")["monthly_return"].shift(-1)
    monthly_fwd = monthly[["code", "date", "fwd_1m"]]

    # IC for both factors
    print("Computing momentum IC...")
    mom_ic = compute_monthly_ic(mom, monthly_fwd, "momentum_normalized")
    val_ic = compute_monthly_ic(val, monthly_fwd, "bm_normalized")

    print(f"  Momentum IC: mean={mom_ic.mean():.4f}, n={len(mom_ic)}")
    print(f"  Value IC:    mean={val_ic.mean():.4f}, n={len(val_ic)}")

    # Factor correlation
    print("\nComputing factor correlation...")
    factor_corr = compute_factor_correlation(mom, val)
    print(f"  Mean correlation: {factor_corr.mean():.4f}")
    print(f"  Std correlation:  {factor_corr.std():.4f}")
    print(f"  N months: {len(factor_corr)}")

    # Comparison table
    print("\n--- Comparison Table ---")
    mom_stats = {"ic_mean": mom_ic.mean(), "ic_std": mom_ic.std()}
    val_stats = {"ic_mean": val_ic.mean(), "ic_std": val_ic.std()}
    table = build_comparison_table(mom_ic, val_ic, mom_stats, val_stats, factor_corr)
    print(table.to_string(index=False))

    # Plot
    print("\nGenerating comparison charts...")
    plot_comparison(mom_ic, val_ic, factor_corr)

    # Save
    table.to_csv(OUTPUT_DIR / "factor_comparison.csv", index=False)
    print(f"Saved: {OUTPUT_DIR}/factor_comparison.csv")


if __name__ == "__main__":
    main()
