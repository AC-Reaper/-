"""
Module: fetch_us_data.py
Description: 获取 S&P 500 成分股近3年日线数据，保存到 data/raw/
Created: 2026-05-07

数据源: yfinance (Yahoo Finance)
"""

import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

# --- Constants ---
LOOKBACK_YEARS = 3
REQUEST_DELAY = 0.15
MAX_RETRIES = 3

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_RAW = PROJECT_ROOT / "data" / "raw"
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"


def get_sp500_tickers() -> pd.DataFrame:
    """Get S&P 500 constituent list from Wikipedia via curl (User-Agent required).

    Returns:
        DataFrame with columns: ticker, name, sector
    """
    import json
    from bs4 import BeautifulSoup

    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
    result = subprocess.run(
        ["curl", "-s", "-H", "User-Agent: Mozilla/5.0", url],
        capture_output=True, text=True, timeout=30,
    )
    soup = BeautifulSoup(result.stdout, "html.parser")
    table = soup.find("table", {"id": "constituents"})
    if table is None:
        raise RuntimeError("Could not find S&P 500 constituents table on Wikipedia")

    rows = table.find_all("tr")[1:]
    data = []
    for row in rows:
        cols = row.find_all("td")
        if len(cols) >= 2:
            ticker = cols[0].text.strip().replace(".", "-")
            name = cols[1].text.strip()
            sector = cols[3].text.strip() if len(cols) > 3 else ""
            data.append({"ticker": ticker, "name": name, "sector": sector})
    return pd.DataFrame(data)


def fetch_one_ticker(ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
    """Fetch one ticker's daily OHLCV data via yfinance.

    Args:
        ticker: Yahoo Finance ticker (e.g., 'AAPL')
        start_date: 'YYYY-MM-DD'
        end_date: 'YYYY-MM-DD'

    Returns:
        DataFrame: date, open, high, low, close, volume — or empty on failure
    """
    for attempt in range(MAX_RETRIES):
        try:
            df = yf.download(
                ticker, start=start_date, end=end_date,
                auto_adjust=False, progress=False,
            )
            if df.empty:
                return pd.DataFrame()

            # yfinance returns multi-level columns; flatten them
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            # Standardize column names to lowercase
            df.columns = [c.lower() for c in df.columns]
            df = df.reset_index()
            # Standardize column names: lowercase and rename 'Date' to 'date'
            rename_map = {}
            for col in df.columns:
                if col.lower() == "date":
                    rename_map[col] = "date"
            df = df.rename(columns=rename_map)
            df["ticker"] = ticker
            # Rename to match A-share column conventions
            keep_cols = {
                "ticker": "code", "date": "date", "open": "open",
                "high": "high", "low": "low", "close": "close", "volume": "volume",
            }
            cols_in = [c for c in keep_cols if c in df.columns]
            df = df[cols_in].rename(columns=keep_cols)
            df["date"] = pd.to_datetime(df["date"])
            return df

        except Exception:
            if attempt >= MAX_RETRIES - 1:
                return pd.DataFrame()
            time.sleep(1.0)


def fetch_all_sp500() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fetch all S&P 500 daily data.

    Returns:
        (combined_daily, constituents)
    """
    constituents = get_sp500_tickers()
    print(f"S&P 500 constituents: {len(constituents)}")

    end_date = pd.Timestamp.now().strftime("%Y-%m-%d")
    start_date = (pd.Timestamp.now() - pd.DateOffset(years=LOOKBACK_YEARS)).strftime("%Y-%m-%d")
    print(f"Date range: {start_date} ~ {end_date}")

    all_data = []
    failed = []

    for i, (_, row) in enumerate(constituents.iterrows()):
        ticker = row["ticker"]
        print(f"  [{i+1}/{len(constituents)}] {ticker} ...", end=" ")
        df = fetch_one_ticker(ticker, start_date, end_date)
        if df.empty:
            failed.append(ticker)
            print("FAILED")
        else:
            all_data.append(df)
            print(f"{len(df)} rows")
        time.sleep(REQUEST_DELAY)

    if failed:
        print(f"\nFailed: {len(failed)} tickers: {failed}")

    combined = pd.concat(all_data, ignore_index=True)
    return combined, constituents


def clean_data(daily: pd.DataFrame) -> pd.DataFrame:
    """Basic cleaning: remove rows with NaN close, handle suspensions."""
    daily = daily.sort_values(["code", "date"]).reset_index(drop=True)
    daily = daily.dropna(subset=["close"])

    # Forward-fill close for up to 5-day gaps
    def fill_gaps(group):
        stock_code = group.name  # groupby key
        group = group.set_index("date")
        group["close"] = group["close"].ffill(limit=5)
        group["volume"] = group["volume"].fillna(0)
        for col in ["open", "high", "low"]:
            if col in group.columns and "close" in group.columns:
                group[col] = group[col].fillna(group["close"])
        group = group.reset_index()
        group["code"] = stock_code
        return group

    daily = daily.groupby("code", group_keys=False).apply(fill_gaps)
    daily = daily.dropna(subset=["close"]).reset_index(drop=True)

    print(f"Cleaned: {len(daily)} rows, {daily['code'].nunique()} tickers")
    return daily


def main():
    DATA_RAW.mkdir(parents=True, exist_ok=True)

    print("=" * 50)
    print("Step 1: Fetching S&P 500 daily data...")
    print("=" * 50)
    daily, constituents = fetch_all_sp500()

    print("\n" + "=" * 50)
    print("Step 2: Cleaning...")
    print("=" * 50)
    daily = clean_data(daily)

    print("\n" + "=" * 50)
    print("Step 3: Saving...")
    print("=" * 50)
    constituents.to_csv(DATA_RAW / "sp500_constituents.csv", index=False)
    daily.to_parquet(DATA_RAW / "sp500_daily.parquet", index=False)

    print(f"Saved to {DATA_RAW}/")
    print(f"  sp500_constituents.csv: {len(constituents)} tickers")
    print(f"  sp500_daily.parquet: {len(daily)} rows, "
          f"{daily['date'].min().date()} ~ {daily['date'].max().date()}")


if __name__ == "__main__":
    main()
