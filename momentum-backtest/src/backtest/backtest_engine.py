"""
Module: backtest_engine.py
Description: 动量因子分层回测 — 5分组等权月度调仓，多空组合
Created: 2026-05-07
"""

from pathlib import Path

import numpy as np
import pandas as pd

# --- Constants ---
N_GROUPS = 5  # 分层数量（5分位）

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
OUTPUT_DIR = PROJECT_ROOT / "outputs"


def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """加载因子数据和月度收益数据。

    Returns:
        (factor_df, monthly_df)
    """
    factor_path = INTERIM_DIR / "momentum_factor.parquet"
    monthly_path = INTERIM_DIR / "monthly_returns.parquet"

    if not factor_path.exists():
        raise FileNotFoundError(
            f"Factor data not found. Run src/factors/momentum.py first."
        )

    factor_df = pd.read_parquet(factor_path)
    monthly_df = pd.read_parquet(monthly_path)

    factor_df["date"] = pd.to_datetime(factor_df["date"])
    monthly_df["date"] = pd.to_datetime(monthly_df["date"])

    return factor_df, monthly_df


def run_stratified_backtest(
    factor_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """执行分层回测。

    每月月末按动量因子值将股票分为N_GROUPS组（等权），计算各组下个月的收益率。
    同时构建多空组合：做多第5组（高动量）、做空第1组（低动量）。

    Args:
        factor_df: 因子数据，columns: code, date, momentum_normalized
        monthly_df: 月度数据，columns: code, date, monthly_return

    Returns:
        (group_returns_df, long_short_df)
        group_returns_df: date × group 的月度收益矩阵
        long_short_df: date, long_short_return
    """
    # 只使用标准化后的因子值进行分组
    factor_df = factor_df[["code", "date", "momentum_normalized"]].copy()
    monthly_df = monthly_df[["code", "date", "monthly_return"]].copy()

    # 对每个调仓日：用当月因子值预测下月收益
    rebalance_dates = sorted(factor_df["date"].unique())
    group_returns: list[dict] = []
    long_short_records: list[dict] = []

    for i, date_t in enumerate(rebalance_dates[:-1]):  # 最后一个月无下月收益
        # 当月因子值（截面）
        factors_t = factor_df[factor_df["date"] == date_t].dropna(
            subset=["momentum_normalized"]
        )
        if len(factors_t) < N_GROUPS * 10:  # 样本太少则跳过
            continue

        # 下月收益
        next_month = rebalance_dates[i + 1]
        returns_next = monthly_df[monthly_df["date"] == next_month][
            ["code", "monthly_return"]
        ].dropna()

        # 合并因子与下月收益
        merged = factors_t.merge(returns_next, on="code", how="inner")
        if len(merged) < N_GROUPS * 10:
            continue

        # 按因子值排序后分组
        merged = merged.sort_values("momentum_normalized")
        merged["group"] = pd.qcut(
            merged["momentum_normalized"],
            q=N_GROUPS,
            labels=range(1, N_GROUPS + 1),
        )

        # 各组等权收益
        group_return = merged.groupby("group")["monthly_return"].mean()
        record = {"date": next_month}
        for g in range(1, N_GROUPS + 1):
            record[f"Q{g}"] = group_return.get(g, np.nan)
        group_returns.append(record)

        # 多空组合：Q5 - Q1
        long_short = group_return.get(N_GROUPS, np.nan) - group_return.get(1, np.nan)
        long_short_records.append({"date": next_month, "long_short_return": long_short})

    group_df = pd.DataFrame(group_returns).set_index("date")
    ls_df = pd.DataFrame(long_short_records).set_index("date")

    return group_df, ls_df


def main():
    """主流程：加载 → 回测 → 保存结果。"""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading factor and monthly return data...")
    factor_df, monthly_df = load_data()
    print(f"  Factors: {len(factor_df)} rows, {factor_df['code'].nunique()} stocks")
    print(f"  Monthly returns: {len(monthly_df)} rows")

    print("Running stratified backtest...")
    group_df, ls_df = run_stratified_backtest(factor_df, monthly_df)
    print(f"  Backtest period: {group_df.index[0].date()} ~ {group_df.index[-1].date()}")
    print(f"  {len(group_df)} rebalance months")
    print(f"  Mean monthly long-short return: {ls_df['long_short_return'].mean():.4%}")

    # Print group average monthly returns
    print("\n  Average monthly returns by group:")
    for col in group_df.columns:
        print(f"    {col}: {group_df[col].mean():.4%}")

    print("\nSaving backtest results...")
    group_df.to_csv(OUTPUT_DIR / "group_returns.csv")
    ls_df.to_csv(OUTPUT_DIR / "long_short_returns.csv")

    # Also save to interim for metrics module
    group_df.to_parquet(INTERIM_DIR / "group_returns.parquet")
    ls_df.to_parquet(INTERIM_DIR / "long_short_returns.parquet")
    print(f"Saved to {OUTPUT_DIR}/ and {INTERIM_DIR}/")


if __name__ == "__main__":
    main()
