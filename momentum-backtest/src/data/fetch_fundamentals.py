"""
Module: fetch_fundamentals.py
Description: 获取HS300成分股每股净资产(BPS)数据，用于价值因子(BM)计算
Created: 2026-05-07

数据源: akShare stock_financial_abstract
BM Ratio = BPS / Price，衡量股票的"便宜"程度
"""

import time
from pathlib import Path

import akshare as ak
import pandas as pd

# --- Constants ---
BPS_INDICATOR = "每股净资产"  # akshare 中的指标名称
REQUEST_DELAY = 0.2
MAX_RETRIES = 3

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_RAW = PROJECT_ROOT / "data" / "raw"
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"


def fetch_bps_for_stock(code: str) -> pd.Series | None:
    """获取单只股票的每股净资产历史季度数据。

    Args:
        code: 6位股票代码

    Returns:
        Series indexed by report_date (quarter-end), values are BPS, or None on failure
    """
    for attempt in range(MAX_RETRIES):
        try:
            df = ak.stock_financial_abstract(symbol=code)
            bps_row = df[df["指标"] == BPS_INDICATOR]
            if bps_row.empty:
                print(f"  [WARN] {code}: no '{BPS_INDICATOR}' indicator found")
                return None

            # Extract date columns (YYYYMMDD format)
            date_cols = [
                c for c in bps_row.columns if isinstance(c, str) and c.isdigit() and len(c) == 8
            ]
            values = {}
            for col in date_cols:
                val = bps_row[col].values[0]
                try:
                    values[pd.Timestamp(col)] = float(val)
                except (ValueError, TypeError):
                    continue

            return pd.Series(values, name=code).sort_index()

        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                time.sleep(1.0)
            else:
                print(f"  [WARN] {code}: failed — {e}")
                return None


def fetch_all_bps() -> pd.DataFrame:
    """获取全部HS300成分股的BPS数据。

    Returns:
        DataFrame: rows=report_date, columns=stock_code, values=BPS
    """
    constituents = pd.read_csv(DATA_RAW / "hs300_constituents.csv")
    codes = constituents["code"].astype(str).str.zfill(6).tolist()

    print(f"Fetching BPS for {len(codes)} stocks...")
    all_bps: dict[str, pd.Series] = {}
    failed: list[str] = []

    for i, code in enumerate(codes):
        print(f"  [{i+1}/{len(codes)}] {code} ...", end=" ")
        bps = fetch_bps_for_stock(code)
        if bps is not None and len(bps) > 0:
            all_bps[code] = bps
            print(f"{len(bps)} quarters")
        else:
            failed.append(code)
            print("FAILED")
        time.sleep(REQUEST_DELAY)

    if failed:
        print(f"\nFailed: {len(failed)} stocks: {failed}")

    # Combine into wide DataFrame
    bps_df = pd.DataFrame(all_bps)
    bps_df.index.name = "report_date"
    bps_df = bps_df.sort_index()
    return bps_df


def main():
    """三步验证法 + 全量获取。"""
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)

    # --- Step 1: 样本探查 (3 stocks) ---
    print("=" * 50)
    print("Step 1: Testing on 3 sample stocks...")
    print("=" * 50)
    test_codes = ["600519", "000858", "601318"]
    for code in test_codes:
        bps = fetch_bps_for_stock(code)
        if bps is not None:
            print(f"  {code}: {len(bps)} quarters, "
                  f"range={bps.index[0].date()}~{bps.index[-1].date()}, "
                  f"latest BPS={bps.iloc[-1]:.2f}")

    # --- Step 2: 一致性检查 ---
    print("\n" + "=" * 50)
    print("Step 2: Consistency check...")
    print("=" * 50)
    bps_df = fetch_all_bps()
    print(f"  Shape: {bps_df.shape}")
    print(f"  Date range: {bps_df.index[0].date()} ~ {bps_df.index[-1].date()}")
    print(f"  Stocks: {len(bps_df.columns)}")

    # Check data availability per quarter
    per_quarter = bps_df.notna().sum(axis=1)
    print(f"  Stocks per quarter (last 5):\n{per_quarter.tail(5)}")

    # --- Step 3: Save ---
    print("\n" + "=" * 50)
    print("Step 3: Saving...")
    print("=" * 50)
    bps_df.to_parquet(INTERIM_DIR / "bps_quarterly.parquet")
    print(f"Saved to {INTERIM_DIR}/bps_quarterly.parquet")


if __name__ == "__main__":
    main()
