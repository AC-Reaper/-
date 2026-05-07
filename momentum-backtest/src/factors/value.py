"""
Module: value.py
Description: 计算价值因子（BM Ratio — 账面市值比）
Created: 2026-05-07

BM = BPS / Price，值越高越"便宜"（价值股），是 Fama-French 三因子中的 HML 基础。

关键难点：财报滞后处理。
- 季报在季度结束后约1-2个月才发布
- 每月月末使用"该时点最新可得"的财报数据
- 例如：5月底时Q1报告已发布可用，但Q2报告要到8月底才可用
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mstats

# --- Constants ---
REPORT_LAG_MONTHS = 2  # 财报发布滞后月数
WINSORIZE_LOWER = 0.01
WINSORIZE_UPPER = 0.99

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"


def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load BPS data and monthly price data."""
    bps = pd.read_parquet(INTERIM_DIR / "bps_quarterly.parquet")
    bps.index = pd.to_datetime(bps.index)
    bps.index.name = "report_date"

    monthly = pd.read_parquet(INTERIM_DIR / "monthly_returns.parquet")
    monthly["date"] = pd.to_datetime(monthly["date"])
    return bps, monthly


def align_bps_to_monthly(
    bps: pd.DataFrame,
    monthly: pd.DataFrame,
) -> pd.DataFrame:
    """将季度BPS对齐到月度调仓日，使用最新可得数据。

    For each month-end date T, find the latest report_date D such that
    D + REPORT_LAG_MONTHS months <= T. This simulates the real-world constraint
    that financial reports are not available immediately after quarter-end.

    Args:
        bps: wide DataFrame, index=report_date, columns=stock_code
        monthly: long DataFrame with columns code, date, close

    Returns:
        DataFrame with columns: code, date, bps, close, bm_raw
    """
    month_dates = sorted(monthly["date"].unique())
    report_dates = sorted(bps.index)

    # For each month-end, compute the "available until" cutoff
    # We can use the report_date as-is, and shift the month-end backward
    # Actually simpler: for each month T, filter report_dates where
    # report_date + lag <= T, then take the max
    records = []
    for t in month_dates:
        # Latest report available at time t (accounting for lag)
        cutoff = t - pd.DateOffset(months=REPORT_LAG_MONTHS)
        available = [d for d in report_dates if d <= cutoff]
        if not available:
            continue
        latest_report = max(available)

        # Get BPS for this report date and prices at month-end t
        bps_slice = bps.loc[latest_report].dropna()
        month_slice = monthly[monthly["date"] == t][["code", "close"]].dropna()

        merged = month_slice.merge(
            bps_slice.reset_index().rename(columns={latest_report: "bps", "index": "code"}),
            on="code",
            how="inner",
        )
        if len(merged) == 0:
            continue

        merged["date"] = t
        merged["bm_raw"] = merged["bps"] / merged["close"]
        records.append(merged[["code", "date", "bps", "close", "bm_raw"]])

    result = pd.concat(records, ignore_index=True)
    return result


def winsorize_and_standardize(bm_df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional winsorize (1%/99%) and z-score standardize BM factor.

    Args:
        bm_df: DataFrame with columns code, date, bm_raw

    Returns:
        DataFrame with added columns: bm_winsorized, bm_normalized
    """
    result = bm_df.copy()

    def _process_month(group: pd.DataFrame) -> pd.DataFrame:
        group_date = group.name
        raw = group["bm_raw"].values
        group["bm_winsorized"] = mstats.winsorize(
            raw, limits=(WINSORIZE_LOWER, 1 - WINSORIZE_UPPER)
        )
        mean = group["bm_winsorized"].mean()
        std = group["bm_winsorized"].std()
        group["bm_normalized"] = (group["bm_winsorized"] - mean) / std if std > 0 else 0.0
        group["date"] = group_date
        return group

    result = result.groupby("date", group_keys=False).apply(_process_month)
    return result


def main():
    """Main: load → align → normalize → save."""
    print("Loading data...")
    bps, monthly = load_data()
    print(f"  BPS: {bps.shape[0]} quarters × {bps.shape[1]} stocks")
    print(f"  Monthly: {len(monthly)} rows, {monthly['date'].nunique()} dates")

    print("Aligning BPS to monthly rebalance dates (lag={}m)...".format(REPORT_LAG_MONTHS))
    bm_df = align_bps_to_monthly(bps, monthly)
    print(f"  BM observations: {len(bm_df)}")
    print(f"  Stocks per month (avg): {bm_df.groupby('date').size().mean():.0f}")
    print(f"  Date range: {bm_df['date'].min().date()} ~ {bm_df['date'].max().date()}")
    print(f"  bm_raw: mean={bm_df['bm_raw'].mean():.4f}, std={bm_df['bm_raw'].std():.4f}")

    print("Winsorizing and standardizing...")
    bm_df = winsorize_and_standardize(bm_df)
    print(f"  bm_normalized: mean={bm_df['bm_normalized'].mean():.4f}, "
          f"std={bm_df['bm_normalized'].std():.4f}")

    print("Saving...")
    bm_df.to_parquet(INTERIM_DIR / "value_factor.parquet", index=False)
    print(f"Saved to {INTERIM_DIR}/value_factor.parquet ({len(bm_df)} rows)")


if __name__ == "__main__":
    main()
