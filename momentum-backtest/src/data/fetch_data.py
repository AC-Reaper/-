"""
Module: fetch_data.py
Description: 获取沪深300成分股近3年日线数据（前复权），保存到 data/raw/
Created: 2026-05-07
"""

import time
from pathlib import Path

import akshare as ak
import pandas as pd

# --- Constants ---
TRADING_DAYS_PER_YEAR = 252  # A股年均交易日
LOOKBACK_YEARS = 3
REQUEST_DELAY = 0.2  # API调用间隔，避免被限流（Sina源较宽容）
MAX_RETRIES = 3  # 单只股票最大重试次数

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_RAW = PROJECT_ROOT / "data" / "raw"


def _exchange_prefix(code: str) -> str:
    """将纯数字代码转换为 ak.stock_zh_a_daily 所需的交易所前缀格式。

    Args:
        code: 6位数字代码，如 '600519', '000001'

    Returns:
        带前缀的代码，如 'sh600519', 'sz000001'
    """
    if code.startswith("6"):
        return f"sh{code}"
    return f"sz{code}"


def get_hs300_constituents() -> pd.DataFrame:
    """获取当前沪深300成分股列表。

    Returns:
        DataFrame with columns: code, name, inclusion_date
    """
    df = ak.index_stock_cons(symbol="000300")
    df = df.rename(
        columns={"品种代码": "code", "品种名称": "name", "纳入日期": "inclusion_date"}
    )
    df["code"] = df["code"].astype(str).str.zfill(6)
    df["inclusion_date"] = pd.to_datetime(df["inclusion_date"])
    return df[["code", "name", "inclusion_date"]]


def fetch_one_stock(code: str, start_date: str, end_date: str) -> pd.DataFrame:
    """获取单只股票的历史日线数据（前复权），含重试逻辑。

    Args:
        code: 6位股票代码
        start_date: 起始日期 'YYYYMMDD'
        end_date: 结束日期 'YYYYMMDD'

    Returns:
        DataFrame with columns: code, date, open, high, low, close, volume
    """
    symbol = _exchange_prefix(code)

    for attempt in range(MAX_RETRIES):
        try:
            df = ak.stock_zh_a_daily(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date,
                adjust="qfq",
            )
            if df.empty:
                return pd.DataFrame()

            df["code"] = code
            df["date"] = pd.to_datetime(df["date"])
            cols = [
                c
                for c in ["code", "date", "open", "high", "low", "close", "volume"]
                if c in df.columns
            ]
            return df[cols]

        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                time.sleep(1.0)
            else:
                print(f"  [WARN] Failed to fetch {code} after {MAX_RETRIES} attempts: {e}")
                return pd.DataFrame()


def fetch_all_hs300_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """获取全部HS300成分股近3年日线数据。

    Returns:
        (combined_daily_data, constituents)
    """
    constituents = get_hs300_constituents()
    print(f"HS300 constituents: {len(constituents)} stocks")

    end_date = pd.Timestamp.now().strftime("%Y%m%d")
    start_date = (pd.Timestamp.now() - pd.DateOffset(years=LOOKBACK_YEARS)).strftime(
        "%Y%m%d"
    )
    print(f"Date range: {start_date} ~ {end_date}")

    all_data: list[pd.DataFrame] = []
    failed: list[str] = []

    for i, (_, row) in enumerate(constituents.iterrows()):
        code: str = str(row["code"])
        name: str = str(row["name"])
        print(f"  [{i + 1}/{len(constituents)}] {code} {name} ...", end=" ")
        df = fetch_one_stock(code, start_date, end_date)
        if df.empty:
            failed.append(code)
            print("FAILED")
        else:
            all_data.append(df)
            print(f"{len(df)} rows")
        time.sleep(REQUEST_DELAY)

    if failed:
        print(f"\nFailed to fetch {len(failed)} stocks: {failed}")

    combined = pd.concat(all_data, ignore_index=True)
    return combined, constituents


def clean_data(daily: pd.DataFrame) -> pd.DataFrame:
    """基础数据清洗。

    1. 停牌处理：前向填充收盘价（最多5天，超过则认为是长期停牌并保留为NaN）
    2. 成交量缺失填0
    3. 从数据中推断每只股票的 earliest_date 作为近似上市日期

    Args:
        daily: 合并后的日线数据

    Returns:
        清洗后的日线数据
    """
    daily = daily.sort_values(["code", "date"]).reset_index(drop=True)

    def fill_suspension(group: pd.DataFrame) -> pd.DataFrame:
        """单只股票的停牌填充。"""
        group = group.set_index("date")
        group["close"] = group["close"].ffill(limit=5)
        group["volume"] = group["volume"].fillna(0)
        for col in ["open", "high", "low"]:
            if col in group.columns:
                group[col] = group[col].fillna(group["close"])
        return group.reset_index()

    daily = daily.groupby("code", group_keys=False).apply(fill_suspension)
    daily = daily.dropna(subset=["close"])
    daily = daily.reset_index(drop=True)

    print(f"Cleaned: {len(daily)} rows, {daily['code'].nunique()} stocks")
    return daily


def main():
    """主流程：获取 → 清洗 → 保存。"""
    DATA_RAW.mkdir(parents=True, exist_ok=True)

    print("=" * 50)
    print("Step 1: Fetching HS300 daily data...")
    print("=" * 50)
    daily, constituents = fetch_all_hs300_data()

    print("\n" + "=" * 50)
    print("Step 2: Cleaning data...")
    print("=" * 50)
    daily = clean_data(daily)

    print("\n" + "=" * 50)
    print("Step 3: Saving to data/raw/ ...")
    print("=" * 50)
    constituents.to_csv(DATA_RAW / "hs300_constituents.csv", index=False)
    daily.to_parquet(DATA_RAW / "hs300_daily.parquet", index=False)

    print(f"\nSaved:")
    print(f"  hs300_constituents.csv: {len(constituents)} stocks")
    print(f"  hs300_daily.parquet: {len(daily)} rows, "
          f"{daily['date'].min().date()} ~ {daily['date'].max().date()}")


if __name__ == "__main__":
    main()
