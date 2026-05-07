"""
Module: ic_analysis.py
Description: IC（Information Coefficient）分析 —— 动量因子有效性诊断
Created: 2026-05-07

IC 衡量因子值与未来收益的截面相关性，是因子研究最核心的检验指标。
- Rank IC: Spearman 秩相关系数（对异常值更稳健，量化中更常用）
- Pearson IC: Pearson 线性相关系数
- IR (Information Ratio): IC_mean / IC_std，衡量因子稳定性
- IC 衰减: 因子对 T+1, T+2, T+3 月收益的预测力如何衰减
"""

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

matplotlib.use("Agg")

# --- Constants ---
TRADING_DAYS_PER_YEAR = 252
MONTHS_PER_YEAR = 12

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
OUTPUT_DIR = PROJECT_ROOT / "outputs"

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load factor and monthly return data."""
    factor = pd.read_parquet(INTERIM_DIR / "momentum_factor.parquet")
    monthly = pd.read_parquet(INTERIM_DIR / "monthly_returns.parquet")
    factor["date"] = pd.to_datetime(factor["date"])
    monthly["date"] = pd.to_datetime(monthly["date"])
    return factor, monthly


def compute_forward_returns(monthly: pd.DataFrame, forward_periods: int = 3) -> pd.DataFrame:
    """为每只股票计算 forward 1/2/3 个月收益。

    Args:
        monthly: 月度数据，columns: code, date, monthly_return
        forward_periods: 计算未来几个月的 forward return

    Returns:
        DataFrame with columns: code, date, fwd_1m, fwd_2m, fwd_3m
    """
    monthly = monthly.sort_values(["code", "date"]).copy()
    for k in range(1, forward_periods + 1):
        monthly[f"fwd_{k}m"] = monthly.groupby("code")["monthly_return"].shift(-k)
    # 注意：fwd_2m 是 date 之后第2个月的收益，非两个月累计
    return monthly[["code", "date", "fwd_1m", "fwd_2m", "fwd_3m"]]


def compute_ic_series(
    factor: pd.DataFrame,
    monthly_fwd: pd.DataFrame,
    forward_col: str = "fwd_1m",
    method: str = "spearman",
) -> pd.Series:
    """计算每个截面的 IC 序列。

    Args:
        factor: factor data with columns code, date, momentum_normalized
        monthly_fwd: monthly data with forward returns
        forward_col: which forward return to use
        method: 'spearman' for Rank IC, 'pearson' for Pearson IC

    Returns:
        Series indexed by date, values are IC
    """
    merged = factor.merge(monthly_fwd, on=["code", "date"], how="inner")
    merged = merged.dropna(subset=["momentum_normalized", forward_col])

    ic_records: dict[pd.Timestamp, float] = {}
    for date, group in merged.groupby("date"):
        if len(group) < 30:  # 至少需要30个样本才有统计意义
            continue
        if method == "spearman":
            ic, _ = stats.spearmanr(group["momentum_normalized"], group[forward_col])
        else:
            ic, _ = stats.pearsonr(group["momentum_normalized"], group[forward_col])
        ic_records[date] = ic

    return pd.Series(ic_records, name=f"ic_{method}")


def compute_ic_stats(ic_series: pd.Series) -> dict:
    """计算 IC 序列的统计指标。

    Returns:
        dict with keys: mean, std, ir, win_rate, n_months
    """
    return {
        "mean": ic_series.mean(),
        "std": ic_series.std(),
        "ir": ic_series.mean() / ic_series.std() if ic_series.std() > 0 else np.nan,
        "win_rate": (ic_series > 0).mean(),  # IC > 0 的月份占比
        "n_months": len(ic_series),
    }


def compute_ic_decay(
    factor: pd.DataFrame,
    monthly_fwd: pd.DataFrame,
) -> pd.DataFrame:
    """计算 IC 衰减：因子对 T+1/T+2/T+3 的 Rank IC 如何衰减。"""
    results: list[dict] = []
    for k in [1, 2, 3]:
        col = f"fwd_{k}m"
        ic = compute_ic_series(factor, monthly_fwd, forward_col=col, method="spearman")
        stats_dict = compute_ic_stats(ic)
        stats_dict["horizon"] = k
        results.append(stats_dict)
    return pd.DataFrame(results).set_index("horizon")


def plot_ic_series(ic_rank: pd.Series, ic_pearson: pd.Series):
    """Plot IC time series with cumulative mean line."""
    fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)

    for ax, (ic, title, color) in zip(
        axes,
        [
            (ic_rank, "Rank IC (Spearman)", "#0072B2"),
            (ic_pearson, "Pearson IC", "#D55E00"),
        ],
        strict=False,
    ):
        ax.bar(ic.index, ic.values, color=color, alpha=0.6, width=20)
        cum_mean = ic.expanding().mean()
        ax.plot(ic.index, cum_mean.values, color=color, linewidth=2, label="Cumulative Mean")
        ax.axhline(y=0, color="gray", linestyle="--", linewidth=0.8, alpha=0.6)
        ax.axhline(y=ic.mean(), color=color, linestyle=":", linewidth=1, alpha=0.8)
        ax.set_title(title, fontsize=13)
        ax.set_ylabel("IC")
        ax.legend(fontsize=9)
        ax.grid(True, alpha=0.3)

    axes[-1].set_xlabel("Date")
    fig.tight_layout()
    path = OUTPUT_DIR / "ic_series.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Saved: {path}")


def main():
    """Main: load → compute IC → print stats → plot → save."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading data...")
    factor, monthly = load_data()
    print(f"  Factor: {factor.shape[0]} rows, {factor['date'].nunique()} dates")
    print(f"  Monthly: {monthly.shape[0]} rows, {monthly['date'].nunique()} dates")

    # Compute forward returns
    monthly_fwd = compute_forward_returns(monthly, forward_periods=3)

    # --- Rank IC ---
    print("\n" + "=" * 50)
    print("Rank IC (Spearman) — T+1 month")
    print("=" * 50)
    ic_rank = compute_ic_series(factor, monthly_fwd, forward_col="fwd_1m", method="spearman")
    stats_rank = compute_ic_stats(ic_rank)
    print(f"  IC mean:   {stats_rank['mean']:.4f}")
    print(f"  IC std:    {stats_rank['std']:.4f}")
    print(f"  IR:        {stats_rank['ir']:.4f}")
    print(f"  Win rate:  {stats_rank['win_rate']:.2%}")
    print(f"  N months:  {stats_rank['n_months']}")

    # --- Pearson IC ---
    print("\n" + "=" * 50)
    print("Pearson IC — T+1 month")
    print("=" * 50)
    ic_pearson = compute_ic_series(factor, monthly_fwd, forward_col="fwd_1m", method="pearson")
    stats_pearson = compute_ic_stats(ic_pearson)
    print(f"  IC mean:   {stats_pearson['mean']:.4f}")
    print(f"  IC std:    {stats_pearson['std']:.4f}")
    print(f"  IR:        {stats_pearson['ir']:.4f}")
    print(f"  Win rate:  {stats_pearson['win_rate']:.2%}")

    # --- IC Decay ---
    print("\n" + "=" * 50)
    print("IC Decay (Rank IC over horizons)")
    print("=" * 50)
    decay = compute_ic_decay(factor, monthly_fwd)
    for horizon, row in decay.iterrows():
        print(
            f"  T+{horizon}: IC_mean={row['mean']:.4f}, "
            f"IR={row['ir']:.4f}, Win={row['win_rate']:.2%}"
        )

    # --- Plot ---
    print("\nGenerating IC series chart...")
    plot_ic_series(ic_rank, ic_pearson)

    # --- Save ---
    ic_rank.to_csv(OUTPUT_DIR / "ic_rank_series.csv", header=True)
    ic_pearson.to_csv(OUTPUT_DIR / "ic_pearson_series.csv", header=True)
    decay.to_csv(OUTPUT_DIR / "ic_decay.csv")
    print(f"\nData saved to {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
