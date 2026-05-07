"""
Module: param_sweep.py
Description: 动量因子参数扫描 —— 对比不同形成期（3/6/9/12月）下的 IC 表现
Created: 2026-05-07
"""

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from scipy.stats import mstats

matplotlib.use("Agg")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
OUTPUT_DIR = PROJECT_ROOT / "outputs"

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

SKIP_MONTH = 1  # 跳过最近1个月（避免短期反转）
WINSORIZE_LOWER = 0.01
WINSORIZE_UPPER = 0.99
FORMATION_PERIODS = [3, 6, 9, 12]  # 待扫描的形成期参数


def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load daily and monthly data."""
    daily = pd.read_parquet(PROJECT_ROOT / "data" / "raw" / "hs300_daily.parquet")
    daily["date"] = pd.to_datetime(daily["date"])
    return daily


def compute_momentum_for_period(
    monthly: pd.DataFrame,
    months: int,
) -> pd.DataFrame:
    """计算指定形成期的动量因子。

    Args:
        monthly: 月度returns数据
        months: 形成期月数（如 3/6/9/12）

    Returns:
        DataFrame: code, date, momentum_normalized
    """
    monthly = monthly.sort_values(["code", "date"]).reset_index(drop=True)
    monthly["momentum_raw"] = (
        monthly.groupby("code")["monthly_return"]
        .transform(
            lambda x: x.rolling(months, min_periods=months).apply(
                lambda r: np.prod(1 + r) - 1
            )
        )
        .shift(SKIP_MONTH)
    )
    factor_df = monthly[["code", "date", "momentum_raw"]].dropna(
        subset=["momentum_raw"]
    )

    # Winsorize + normalize cross-sectionally
    def _process(g):
        g_date = g.name
        raw = g["momentum_raw"].values
        g["momentum_winsorized"] = mstats.winsorize(
            raw, limits=(WINSORIZE_LOWER, 1 - WINSORIZE_UPPER)
        )
        mean = g["momentum_winsorized"].mean()
        std = g["momentum_winsorized"].std()
        g["momentum_normalized"] = (g["momentum_winsorized"] - mean) / std if std > 0 else 0.0
        g["date"] = g_date
        return g

    factor_df = factor_df.groupby("date", group_keys=False).apply(_process)
    return factor_df[["code", "date", "momentum_normalized"]]


def compute_rank_ic(
    factor_df: pd.DataFrame, monthly_fwd: pd.DataFrame
) -> pd.Series:
    """Compute monthly Rank IC between factor and T+1 forward return."""
    merged = factor_df.merge(monthly_fwd, on=["code", "date"], how="inner")
    merged = merged.dropna(subset=["momentum_normalized", "fwd_1m"])

    ic_records = {}
    for date, g in merged.groupby("date"):
        if len(g) >= 30:
            ic, _ = stats.spearmanr(g["momentum_normalized"], g["fwd_1m"])
            ic_records[date] = ic
    return pd.Series(ic_records)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    daily = load_data()
    print(f"Daily data: {len(daily)} rows, {daily['code'].nunique()} stocks")

    # Build monthly data once
    daily["year_month"] = daily["date"].dt.to_period("M")
    month_end = (
        daily.sort_values("date")
        .groupby(["code", "year_month"], group_keys=False)
        .last()
        .reset_index()
    )
    month_end = month_end.sort_values(["code", "date"])
    month_end["monthly_return"] = month_end.groupby("code")["close"].pct_change()
    month_end.loc[
        (month_end["monthly_return"] > 5) | (month_end["monthly_return"] < -0.8),
        "monthly_return",
    ] = np.nan
    monthly = month_end[["code", "date", "monthly_return"]]

    # Forward returns
    monthly = monthly.sort_values(["code", "date"])
    monthly["fwd_1m"] = monthly.groupby("code")["monthly_return"].shift(-1)
    monthly_fwd = monthly[["code", "date", "fwd_1m"]]

    # Sweep formation periods
    results: dict[int, dict] = {}
    ic_series: dict[int, pd.Series] = {}

    for months in FORMATION_PERIODS:
        print(f"\nFormation period = {months} months ...")
        factor = compute_momentum_for_period(monthly, months)
        ic = compute_rank_ic(factor, monthly_fwd)

        results[months] = {
            "ic_mean": ic.mean(),
            "ic_std": ic.std(),
            "ir": ic.mean() / ic.std() if ic.std() > 0 else np.nan,
            "win_rate": (ic > 0).mean(),
            "n_months": len(ic),
        }
        ic_series[months] = ic
        print(
            f"  IC mean={ic.mean():.4f}, IR={results[months]['ir']:.4f}, "
            f"win={results[months]['win_rate']:.1%}, n={len(ic)}"
        )

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))

    # Left: IC mean bar chart
    periods = list(results.keys())
    ic_means = [results[p]["ic_mean"] for p in periods]
    colors_bar = ["#D55E00" if v < 0 else "#009E73" for v in ic_means]

    ax0 = axes[0]
    bars = ax0.bar(
        [str(p) for p in periods], ic_means, color=colors_bar, alpha=0.7,
        edgecolor="white", linewidth=0.8,
    )
    for bar, val in zip(bars, ic_means):
        ax0.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.001 if val >= 0 else bar.get_height() - 0.003,
            f"{val:.4f}", ha="center", fontsize=11, fontweight="bold",
        )
    ax0.axhline(y=0, color="gray", linestyle="--", linewidth=0.8)
    ax0.set_title("Rank IC Mean by Formation Period", fontsize=13)
    ax0.set_xlabel("Formation Period (months)")
    ax0.set_ylabel("Mean Rank IC")
    ax0.grid(True, alpha=0.3, axis="y")

    # Right: IC series overlay
    ax1 = axes[1]
    colors = ["#0072B2", "#E69F00", "#009E73", "#56B4E9"]  # Wong palette
    for months, color in zip(FORMATION_PERIODS, colors):
        ic = ic_series[months]
        cum_mean = ic.expanding().mean()
        ax1.plot(ic.index, cum_mean.values, color=color, linewidth=2,
                 label=f"{months}m (mean={ic.mean():.4f})")
    ax1.axhline(y=0, color="gray", linestyle="--", linewidth=0.8)
    ax1.set_title("Cumulative Mean IC by Formation Period", fontsize=13)
    ax1.set_xlabel("Date")
    ax1.set_ylabel("Cumulative Mean IC")
    ax1.legend(fontsize=9)
    ax1.grid(True, alpha=0.3)

    fig.tight_layout()
    path = OUTPUT_DIR / "param_sweep.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"\nSaved: {path}")

    # Save data
    sweep_df = pd.DataFrame(results).T
    sweep_df.to_csv(OUTPUT_DIR / "param_sweep.csv")
    print(f"Saved: {OUTPUT_DIR}/param_sweep.csv")


if __name__ == "__main__":
    main()
