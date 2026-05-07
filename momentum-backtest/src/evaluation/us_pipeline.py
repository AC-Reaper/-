"""
Module: us_pipeline.py
Description: 美股 S&P 500 动量+价值因子完整回测 + A股/美股跨市场对比
Created: 2026-05-07

复用现有 backtest_engine, ic_analysis 等模块，只换数据输入。
"""

import sys
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf

matplotlib.use("Agg")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.backtest.backtest_engine import run_stratified_backtest  # noqa: E402
from src.evaluation.ic_analysis import (  # noqa: E402
    compute_forward_returns,
    compute_ic_series,
    compute_ic_stats,
)
from src.factors.momentum import (  # noqa: E402
    compute_momentum_factor,
    compute_monthly_returns as _mom_monthly,
    load_daily_data as _mom_load,
    winsorize_and_standardize as _mom_ws,
)

INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
DATA_RAW = PROJECT_ROOT / "data" / "raw"

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

FORMATION_MONTHS = 6
SKIP_MONTH = 1
N_GROUPS = 5
WONG = ["#0072B2", "#D55E00", "#E69F00", "#009E73", "#56B4E9"]


# ---- Load US daily data ----
def load_us_daily() -> pd.DataFrame:
    df = pd.read_parquet(DATA_RAW / "sp500_daily.parquet")
    df["date"] = pd.to_datetime(df["date"])
    return df


# ---- US Momentum Factor ----
def compute_us_momentum() -> pd.DataFrame:
    """Reuse momentum.py logic on US data."""
    daily = load_us_daily()
    # Build monthly returns from daily
    daily = daily.copy()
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
    monthly = month_end[["code", "date", "close", "monthly_return"]].copy()

    # Momentum factor
    factor = compute_momentum_factor(monthly)
    from scipy.stats import mstats
    WINSORIZE_LOWER, WINSORIZE_UPPER = 0.01, 0.99

    def _process(g):
        g_date = g.name
        raw = g["momentum_raw"].values
        g["momentum_winsorized"] = mstats.winsorize(raw, limits=(WINSORIZE_LOWER, 1 - WINSORIZE_UPPER))
        mean = g["momentum_winsorized"].mean()
        std = g["momentum_winsorized"].std()
        g["momentum_normalized"] = (g["momentum_winsorized"] - mean) / std if std > 0 else 0.0
        g["date"] = g_date
        return g
    factor = factor.groupby("date", group_keys=False).apply(_process)

    factor.to_parquet(INTERIM_DIR / "us_momentum_factor.parquet", index=False)
    monthly.to_parquet(INTERIM_DIR / "us_monthly_returns.parquet", index=False)
    print(f"  US momentum: {len(factor)} rows, {factor['date'].nunique()} dates")
    return factor, monthly


# ---- US Value Factor ----
def fetch_us_book_values(tickers: list[str]) -> pd.DataFrame:
    """Get bookValue per share from yfinance ticker info."""
    records = []
    for i, t in enumerate(tickers):
        try:
            info = yf.Ticker(t).info
            bv = info.get("bookValue")
            if bv is not None and bv > 0:
                records.append({"code": t, "book_value": float(bv)})
        except Exception:
            pass
        if (i + 1) % 50 == 0:
            print(f"    fetched {i+1}/{len(tickers)} book values")
    return pd.DataFrame(records)


def compute_us_value() -> pd.DataFrame:
    """Compute BM factor for US stocks using yfinance bookValue."""
    constituents = pd.read_csv(DATA_RAW / "sp500_constituents.csv")
    tickers = constituents["ticker"].tolist()

    print("  Fetching book values...")
    bv_df = fetch_us_book_values(tickers)
    print(f"    Got {len(bv_df)} book values")

    # Get latest close price for each ticker
    daily = load_us_daily()
    latest_prices = (
        daily.sort_values("date").groupby("code").last()[["close"]].reset_index()
    )

    # BM = Book Value / Price (per share)
    bm = bv_df.merge(latest_prices, on="code", how="inner")
    bm["bm_raw"] = bm["book_value"] / bm["close"]
    print(f"  bm_raw: mean={bm['bm_raw'].mean():.4f}, median={bm['bm_raw'].median():.4f}")

    # For monthly backtest, we need BM at each month-end.
    # Simplified: use the latest available BM as constant over the period.
    # Merge with monthly data to get the factor at each date.
    monthly = pd.read_parquet(INTERIM_DIR / "us_monthly_returns.parquet")
    monthly["date"] = pd.to_datetime(monthly["date"])

    # Attach BM to each monthly observation (BM changes slowly, acceptable simplification)
    value_factor = monthly[["code", "date"]].merge(
        bm[["code", "bm_raw"]], on="code", how="inner"
    )

    # Cross-sectional winsorize + standardize
    from scipy.stats import mstats
    WINSORIZE_LOWER, WINSORIZE_UPPER = 0.01, 0.99

    def _process_val(g):
        g_date = g.name
        raw = g["bm_raw"].values
        g["bm_winsorized"] = mstats.winsorize(raw, limits=(WINSORIZE_LOWER, 1 - WINSORIZE_UPPER))
        mean = g["bm_winsorized"].mean()
        std = g["bm_winsorized"].std()
        g["bm_normalized"] = (g["bm_winsorized"] - mean) / std if std > 0 else 0.0
        g["date"] = g_date
        return g
    value_factor = value_factor.groupby("date", group_keys=False).apply(_process_val)

    value_factor.to_parquet(INTERIM_DIR / "us_value_factor.parquet", index=False)
    print(f"  US value: {len(value_factor)} rows, {value_factor['date'].nunique()} dates")
    return value_factor


# ---- Backtest + IC for US ----
def run_us_backtest(factor_df: pd.DataFrame, monthly_df: pd.DataFrame, label: str) -> dict:
    """Run backtest + IC analysis for a US factor."""
    factor_df = factor_df.rename(
        columns={c: "momentum_normalized" for c in factor_df.columns if "normalized" in c}
    )
    group_df, ls_df, turnover_df = run_stratified_backtest(factor_df, monthly_df)
    ls_r = ls_df["long_short_return"]

    monthly_fwd = compute_forward_returns(monthly_df, forward_periods=3)
    ic_rank = compute_ic_series(factor_df, monthly_fwd, "fwd_1m", "spearman")
    ic_stats = compute_ic_stats(ic_rank)

    print(f"  [{label}] IC mean={ic_stats['mean']:.4f}, IR={ic_stats['ir']:.4f}, "
          f"Win={ic_stats['win_rate']:.1%}, LS Sharpe={(ls_r.mean()/ls_r.std()*np.sqrt(12)):.2f}")

    return {
        "group_df": group_df, "ls_df": ls_df, "turnover_df": turnover_df,
        "ic_rank": ic_rank, "ic_stats": ic_stats, "label": label,
    }


# ---- Cross-Market Comparison Charts ----
def plot_cross_market(results: dict):
    """Generate 4 comparison charts: A-share vs US for momentum + value."""
    # Load A-share data
    cn_mom_ic = pd.read_csv(OUTPUT_DIR / "ic_rank_series.csv", index_col=0, parse_dates=True).iloc[:, 0]
    cn_mom_ic.index = pd.to_datetime(cn_mom_ic.index)
    cn_val_ic_raw = pd.read_csv(OUTPUT_DIR / "value_ic_series.csv", index_col=0, parse_dates=True)
    cn_val_ic = cn_val_ic_raw.iloc[:, 0]
    cn_val_ic.index = pd.to_datetime(cn_val_ic.index)
    cn_mom_ls = pd.read_parquet(INTERIM_DIR / "long_short_returns.parquet")
    cn_val_ls = pd.read_csv(OUTPUT_DIR / "value_long_short.csv", index_col=0, parse_dates=True)

    us_mom_ic = results["us_momentum"]["ic_rank"]
    us_val_ic = results["us_value"]["ic_rank"]
    us_mom_ls = results["us_momentum"]["ls_df"]
    us_val_ls = results["us_value"]["ls_df"]

    fig = plt.figure(figsize=(18, 14))
    gs = fig.add_gridspec(2, 2, hspace=0.35, wspace=0.25)

    # --- 1: Momentum IC comparison ---
    ax = fig.add_subplot(gs[0, 0])
    common = cn_mom_ic.index.intersection(us_mom_ic.index)
    ax.plot(common, cn_mom_ic[common].expanding().mean(), color=WONG[0], linewidth=2,
            label=f'CN Mom IC={cn_mom_ic.mean():.4f}')
    ax.plot(common, us_mom_ic[common].expanding().mean(), color=WONG[1], linewidth=2,
            label=f'US Mom IC={us_mom_ic.mean():.4f}')
    ax.axhline(y=0, color='#999999', linestyle='--', linewidth=0.8)
    ax.set_title('Momentum Factor: Cumulative Mean IC', fontsize=13)
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)

    # --- 2: Value IC comparison ---
    ax = fig.add_subplot(gs[0, 1])
    common2 = cn_val_ic.index.intersection(us_val_ic.index)
    ax.plot(common2, cn_val_ic[common2].expanding().mean(), color=WONG[0], linewidth=2,
            label=f'CN Value IC={cn_val_ic.mean():.4f}')
    ax.plot(common2, us_val_ic[common2].expanding().mean(), color=WONG[1], linewidth=2,
            label=f'US Value IC={us_val_ic.mean():.4f}')
    ax.axhline(y=0, color='#999999', linestyle='--', linewidth=0.8)
    ax.set_title('Value Factor: Cumulative Mean IC', fontsize=13)
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)

    # --- 3: 4-factor summary bar ---
    ax = fig.add_subplot(gs[1, 0])
    factors = ['CN Mom', 'US Mom', 'CN Value', 'US Value']
    ic_vals = [cn_mom_ic.mean(), us_mom_ic.mean(), cn_val_ic.mean(), us_val_ic.mean()]
    colors = [WONG[0], WONG[1], WONG[0], WONG[1]]
    bars = ax.bar(factors, ic_vals, color=colors, alpha=0.7, edgecolor='white', linewidth=0.8)
    for bar, val in zip(bars, ic_vals):
        ax.text(bar.get_x() + bar.get_width()/2,
                bar.get_height() + 0.002 if val >= 0 else bar.get_height() - 0.005,
                f'{val:.4f}', ha='center', fontsize=11, fontweight='bold')
    ax.axhline(y=0, color='#999999', linestyle='-', linewidth=0.8)
    ax.set_title('Cross-Market IC Comparison', fontsize=13)
    ax.set_ylabel('Mean Rank IC')
    ax.grid(True, alpha=0.3, axis='y')

    # --- 4: Momentum cumulative P&L ---
    ax = fig.add_subplot(gs[1, 1])
    cn_ls = cn_mom_ls["long_short_return"]
    us_ls = us_mom_ls["long_short_return"]
    cn_cum = (1 + cn_ls).cumprod()
    us_cum = (1 + us_ls).cumprod()
    ax.plot(cn_cum.index, cn_cum.values, color=WONG[0], linewidth=2, label=f'CN Mom LS')
    ax.plot(us_cum.index, us_cum.values, color=WONG[1], linewidth=2, label=f'US Mom LS')
    ax.axhline(y=1.0, color='#999999', linestyle='--', linewidth=0.8)
    ax.set_title('Momentum Long-Short Cumulative P&L', fontsize=13)
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)

    path = OUTPUT_DIR / "cross_market_comparison.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"\nSaved: {path}")


# ---- Main ----
def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Load US data
    print("=" * 60)
    print("US Momentum Factor")
    print("=" * 60)
    us_mom_factor, us_monthly = compute_us_momentum()

    print("\n" + "=" * 60)
    print("US Value Factor")
    print("=" * 60)
    us_val_factor = compute_us_value()

    print("\n" + "=" * 60)
    print("Backtest + IC")
    print("=" * 60)
    results = {}
    for factor_df, monthly_df, label in [
        (us_mom_factor, us_monthly, "us_momentum"),
        (us_val_factor, us_monthly, "us_value"),
    ]:
        results[label] = run_us_backtest(factor_df, monthly_df, label)

    print("\n" + "=" * 60)
    print("Cross-Market Comparison Charts")
    print("=" * 60)
    plot_cross_market(results)

    # Save summary CSV
    cn_ic_csv = pd.read_csv(OUTPUT_DIR / "ic_rank_series.csv", index_col=0, parse_dates=True)
    cn_val_csv = pd.read_csv(OUTPUT_DIR / "value_ic_series.csv", index_col=0, parse_dates=True)
    summary = {
        "cn_momentum_ic": cn_ic_csv.iloc[:, 0].mean(),
        "us_momentum_ic": results["us_momentum"]["ic_rank"].mean(),
        "cn_value_ic": cn_val_csv.iloc[:, 0].mean(),
        "us_value_ic": results["us_value"]["ic_rank"].mean(),
    }
    pd.DataFrame([summary]).to_csv(OUTPUT_DIR / "cross_market_summary.csv", index=False)
    print(f"\nSaved: {OUTPUT_DIR}/cross_market_summary.csv")


if __name__ == "__main__":
    main()
