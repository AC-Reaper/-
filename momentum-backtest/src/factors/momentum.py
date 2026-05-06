"""
Module: momentum.py
Description: 计算经典动量因子（T-6至T-1累计收益），月度调仓，去极值+标准化
Created: 2026-05-07

参考：Jegadeesh & Titman (1993), "Returns to Buying Winners and Selling Losers"
动量因子 = 过去6个月（跳过最近1个月以避开短期反转效应）的累计收益
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mstats

# --- Constants ---
MOMENTUM_MONTHS = 6  # 动量回看月数（形成期）
SKIP_MONTH = 1  # 跳过最近1个月（避免短期反转）
WINSORIZE_LOWER = 0.01  # 去极值下界
WINSORIZE_UPPER = 0.99  # 去极值上界

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_RAW = PROJECT_ROOT / "data" / "raw"
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"


def load_daily_data() -> pd.DataFrame:
    """加载清洗后的日线数据。

    Returns:
        DataFrame with columns: code, date, close, volume
    """
    path = DATA_RAW / "hs300_daily.parquet"
    if not path.exists():
        raise FileNotFoundError(
            f"Data not found at {path}. Run src/data/fetch_data.py first."
        )
    df = pd.read_parquet(path)
    df["date"] = pd.to_datetime(df["date"])
    return df


def compute_monthly_returns(daily: pd.DataFrame) -> pd.DataFrame:
    """从日线数据计算每只股票每月月末收盘价。

    每只股票取每月最后一个交易日的前复权收盘价，然后计算月度收益率。

    Args:
        daily: 日线数据

    Returns:
        DataFrame with columns: code, date (month-end), close, monthly_return
    """
    # 生成 year-month 标签用于分组
    daily = daily.copy()
    daily["year_month"] = daily["date"].dt.to_period("M")

    # 每月每只股票取最后一个交易日（月末收盘价）
    month_end = daily.sort_values("date").groupby(
        ["code", "year_month"], group_keys=False
    ).last().reset_index()

    # 计算月度收益率
    month_end = month_end.sort_values(["code", "date"])
    month_end["monthly_return"] = month_end.groupby("code")["close"].pct_change()

    # 过滤掉收益率为极端值的异常点（如复权数据出错导致的单月暴涨暴跌）
    month_end.loc[
        (month_end["monthly_return"] > 5) | (month_end["monthly_return"] < -0.8),
        "monthly_return",
    ] = np.nan

    return month_end[["code", "date", "year_month", "close", "monthly_return"]]


def compute_momentum_factor(monthly: pd.DataFrame) -> pd.DataFrame:
    """计算动量因子值。

    对每个月末日期T，动量 = 过去 MOMENTUM_MONTHS 个月（T-SKIP_MONTH-MOMENTUM_MONTHS
    到 T-SKIP_MONTH）的累计收益。跳过最近 SKIP_MONTH 个月以避开短期反转效应。

    Args:
        monthly: 月度数据，需包含 code, date, monthly_return 列

    Returns:
        DataFrame with columns: code, date, momentum_raw, momentum_winsorized,
        momentum_normalized
    """
    monthly = monthly.sort_values(["code", "date"]).reset_index(drop=True)

    # 对每只股票计算滚动累计收益（跳过最近1个月）
    # rolling(MOMENTUM_MONTHS) 对过去MOMENTUM_MONTHS行（含当前行）求和
    # shift(SKIP_MONTH) 将结果下移1个月，实现跳过最近1个月
    monthly["momentum_raw"] = (
        monthly.groupby("code")["monthly_return"]
        .transform(
            lambda x: x.rolling(MOMENTUM_MONTHS, min_periods=MOMENTUM_MONTHS).apply(
                lambda r: np.prod(1 + r) - 1
            )
        )
        .shift(SKIP_MONTH)
    )

    # 去掉因子值为NaN的行（没有足够历史数据的月份）
    factor_df = monthly[["code", "date", "momentum_raw"]].dropna(
        subset=["momentum_raw"]
    )
    return factor_df


def winsorize_and_standardize(factor_df: pd.DataFrame) -> pd.DataFrame:
    """对动量因子做截面去极值和标准化。

    每月截面上：
    1. Winsorize 1%/99%：将超出分位数的值压缩到边界
    2. Z-score 标准化：减均值除以标准差

    Args:
        factor_df: 含 code, date, momentum_raw 的 DataFrame

    Returns:
        DataFrame with added columns: momentum_winsorized, momentum_normalized
    """
    result = factor_df.copy()

    def _process_month(group: pd.DataFrame) -> pd.DataFrame:
        # pandas groupby().apply() 会消费分组键列，需手动恢复
        group_date = group.name  # 当前分组的日期
        raw = group["momentum_raw"].values
        group["momentum_winsorized"] = mstats.winsorize(
            raw, limits=(WINSORIZE_LOWER, 1 - WINSORIZE_UPPER)
        )
        mean = group["momentum_winsorized"].mean()
        std = group["momentum_winsorized"].std()
        if std > 0:
            group["momentum_normalized"] = (group["momentum_winsorized"] - mean) / std
        else:
            group["momentum_normalized"] = 0.0
        group["date"] = group_date
        return group

    result = result.groupby("date", group_keys=False).apply(_process_month)
    return result


def main():
    """主流程：加载日线 → 算月度收益 → 算动量因子 → 保存。"""
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading daily data...")
    daily = load_daily_data()
    print(f"  {len(daily)} rows, {daily['code'].nunique()} stocks")

    print("Computing monthly returns...")
    monthly = compute_monthly_returns(daily)
    print(f"  {len(monthly)} stock-month observations")

    print("Computing momentum factor (T-6 to T-1)...")
    factor_df = compute_momentum_factor(monthly)
    print(f"  {len(factor_df)} valid factor values")

    print("Winsorizing and standardizing...")
    factor_df = winsorize_and_standardize(factor_df)
    print(
        f"  momentum_raw: [{factor_df['momentum_raw'].min():.4f}, "
        f"{factor_df['momentum_raw'].max():.4f}]"
    )
    print(
        f"  momentum_normalized: mean={factor_df['momentum_normalized'].mean():.4f}, "
        f"std={factor_df['momentum_normalized'].std():.4f}"
    )

    print("Saving factor data...")
    factor_df.to_parquet(INTERIM_DIR / "momentum_factor.parquet", index=False)
    monthly.to_parquet(INTERIM_DIR / "monthly_returns.parquet", index=False)

    print(f"Saved to {INTERIM_DIR}/")
    print(f"  momentum_factor.parquet: {len(factor_df)} rows")
    print(f"  monthly_returns.parquet: {len(monthly)} rows")
    print(
        f"  Date range: {factor_df['date'].min().date()} ~ "
        f"{factor_df['date'].max().date()}"
    )


if __name__ == "__main__":
    main()
