"""
Module: metrics.py
Description: 回测绩效评估 — 年化收益、波动率、Sharpe、最大回撤，可视化
Created: 2026-05-07
"""

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# Use non-interactive backend for saving to file
matplotlib.use("Agg")

# --- Constants ---
TRADING_DAYS_PER_YEAR = 252  # A股年化系数
RISK_FREE_RATE = 0.02  # 无风险利率 2%
MONTHS_PER_YEAR = 12

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
OUTPUT_DIR = PROJECT_ROOT / "outputs"

# 中文字体设置
plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def load_backtest_results() -> tuple[pd.DataFrame, pd.DataFrame]:
    """加载回测结果。

    Returns:
        (group_returns, long_short_returns)
    """
    group_path = INTERIM_DIR / "group_returns.parquet"
    ls_path = INTERIM_DIR / "long_short_returns.parquet"

    if not ls_path.exists():
        raise FileNotFoundError(
            f"Backtest results not found. Run src/backtest/backtest_engine.py first."
        )

    group_df = pd.read_parquet(group_path)
    ls_df = pd.read_parquet(ls_path)

    group_df.index = pd.to_datetime(group_df.index)
    ls_df.index = pd.to_datetime(ls_df.index)

    return group_df, ls_df


def annualized_return(monthly_returns: pd.Series) -> float:
    """年化收益率。

    Args:
        monthly_returns: 月度收益序列

    Returns:
        年化收益率（小数形式）
    """
    total_return = (1 + monthly_returns).prod() - 1
    n_years = len(monthly_returns) / MONTHS_PER_YEAR
    if n_years <= 0:
        return np.nan
    return (1 + total_return) ** (1 / n_years) - 1


def annualized_volatility(monthly_returns: pd.Series) -> float:
    """年化波动率。

    Args:
        monthly_returns: 月度收益序列

    Returns:
        年化波动率（小数形式）
    """
    return monthly_returns.std() * np.sqrt(MONTHS_PER_YEAR)


def sharpe_ratio(monthly_returns: pd.Series, risk_free_rate: float = RISK_FREE_RATE) -> float:
    """年化夏普比率。

    Args:
        monthly_returns: 月度收益序列
        risk_free_rate: 年化无风险利率

    Returns:
        年化夏普比率
    """
    ann_ret = annualized_return(monthly_returns)
    ann_vol = annualized_volatility(monthly_returns)
    if ann_vol == 0:
        return np.nan
    return (ann_ret - risk_free_rate) / ann_vol


def max_drawdown(monthly_returns: pd.Series) -> float:
    """最大回撤。

    Args:
        monthly_returns: 月度收益序列

    Returns:
        最大回撤（小数形式，正值表示回撤幅度）
    """
    cumulative = (1 + monthly_returns).cumprod()
    running_max = cumulative.cummax()
    drawdown = (cumulative - running_max) / running_max
    return abs(drawdown.min())


def compute_all_metrics(ls_df: pd.DataFrame, group_df: pd.DataFrame) -> dict:
    """计算所有绩效指标。

    Args:
        ls_df: 多空组合月度收益，列 long_short_return
        group_df: 分层收益，列 Q1~Q5

    Returns:
        指标字典
    """
    ls_returns = ls_df["long_short_return"]

    metrics = {
        "period": f"{ls_df.index[0].date()} ~ {ls_df.index[-1].date()}",
        "n_months": len(ls_returns),
        "long_short": {
            "annualized_return": annualized_return(ls_returns),
            "annualized_volatility": annualized_volatility(ls_returns),
            "sharpe_ratio": sharpe_ratio(ls_returns),
            "max_drawdown": max_drawdown(ls_returns),
            "cumulative_return": (1 + ls_returns).prod() - 1,
            "mean_monthly_return": ls_returns.mean(),
        },
    }

    # 各分组指标
    for col in group_df.columns:
        r = group_df[col].dropna()
        if len(r) > 0:
            metrics[f"group_{col}"] = {
                "annualized_return": annualized_return(r),
                "annualized_volatility": annualized_volatility(r),
                "sharpe_ratio": sharpe_ratio(r),
                "cumulative_return": (1 + r).prod() - 1,
            }

    return metrics


def plot_long_short_curve(ls_df: pd.DataFrame):
    """绘制多空组合累计收益曲线。"""
    ls_returns = ls_df["long_short_return"]
    cumulative = (1 + ls_returns).cumprod()

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(cumulative.index, cumulative.values, color="#1f77b4", linewidth=1.5)
    ax.axhline(y=1.0, color="gray", linestyle="--", linewidth=0.8, alpha=0.6)
    ax.fill_between(
        cumulative.index, 1.0, cumulative.values,
        where=(cumulative.values >= 1.0),
        color="#1f77b4", alpha=0.15,
    )
    ax.set_title("Long-Short Portfolio Cumulative Return (Q5 - Q1)", fontsize=14)
    ax.set_xlabel("Date")
    ax.set_ylabel("Cumulative Return")
    ax.grid(True, alpha=0.3)

    # 添加指标标注
    ann_ret = annualized_return(ls_returns)
    sr = sharpe_ratio(ls_returns)
    mdd = max_drawdown(ls_returns)
    text = f"Ann.Ret: {ann_ret:.2%} | Sharpe: {sr:.2f} | MaxDD: {mdd:.2%}"
    ax.text(
        0.02, 0.95, text, transform=ax.transAxes,
        fontsize=10, verticalalignment="top",
        bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5),
    )

    fig.tight_layout()
    path = OUTPUT_DIR / "long_short_curve.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Saved: {path}")


def plot_stratified_returns(group_df: pd.DataFrame):
    """绘制分层回测收益对比图。"""
    avg_returns = group_df.mean()  # 各组平均月度收益
    ann_returns = avg_returns * MONTHS_PER_YEAR  # 年化

    fig, ax = plt.subplots(figsize=(10, 6))

    colors = plt.cm.RdYlGn(np.linspace(0.15, 0.85, len(avg_returns)))
    bars = ax.bar(
        range(1, len(avg_returns) + 1),
        ann_returns.values,
        color=colors,
        edgecolor="white",
        linewidth=0.8,
    )

    # 在柱状图上标注数值
    for bar, val in zip(bars, ann_returns.values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.002 if val >= 0 else bar.get_height() - 0.008,
            f"{val:.2%}",
            ha="center", va="bottom" if val >= 0 else "top",
            fontsize=11, fontweight="bold",
        )

    ax.set_title("Stratified Returns by Momentum Quintile (Annualized)", fontsize=14)
    ax.set_xlabel("Group (1 = Low Momentum, 5 = High Momentum)")
    ax.set_ylabel("Annualized Return")
    ax.set_xticks(range(1, len(avg_returns) + 1))
    ax.set_xticklabels([f"Q{i}" for i in range(1, len(avg_returns) + 1)])
    ax.axhline(y=0, color="gray", linestyle="-", linewidth=0.8, alpha=0.5)
    ax.grid(True, alpha=0.3, axis="y")

    fig.tight_layout()
    path = OUTPUT_DIR / "stratified_returns.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Saved: {path}")


def write_summary(metrics: dict, group_df: pd.DataFrame):
    """将绩效指标写入 summary.md。"""
    ls = metrics["long_short"]

    # 生成一句话结论
    if ls["sharpe_ratio"] > 0.5:
        conclusion = (
            "动量因子在回测期内表现出显著的正向多空收益，"
            "高动量股票持续跑赢低动量股票，A股市场存在动量效应。"
        )
    elif ls["sharpe_ratio"] > 0:
        conclusion = (
            "动量因子在回测期内表现出微弱的多空收益，"
            "高动量股票略跑赢低动量股票，但效应不够显著。"
        )
    else:
        conclusion = (
            "动量因子在回测期内未表现出正向多空收益，"
            "A股市场可能更接近反转效应而非动量效应。"
        )

    lines = [
        "# Momentum Backtest Summary",
        "",
        f"**回测期间**: {metrics['period']}",
        f"**调仓次数**: {metrics['n_months']} 个月",
        "",
        "## 多空组合 (Long-Short: Q5 - Q1)",
        "",
        "| 指标 | 数值 |",
        "|------|------|",
        f"| 年化收益率 | {ls['annualized_return']:.2%} |",
        f"| 年化波动率 | {ls['annualized_volatility']:.2%} |",
        f"| Sharpe Ratio | {ls['sharpe_ratio']:.2f} |",
        f"| 最大回撤 | {ls['max_drawdown']:.2%} |",
        f"| 累计收益 | {ls['cumulative_return']:.2%} |",
        f"| 月均收益 | {ls['mean_monthly_return']:.2%} |",
        "",
        "## 分层收益 (Monthly Rebalance, Equal Weight)",
        "",
        "| 分组 | 年化收益 | 年化波动 | Sharpe | 累计收益 |",
        "|------|----------|----------|--------|----------|",
    ]

    for g in range(1, 6):
        key = f"group_Q{g}"
        if key in metrics:
            m = metrics[key]
            lines.append(
                f"| Q{g} | {m['annualized_return']:.2%} | "
                f"{m['annualized_volatility']:.2%} | "
                f"{m['sharpe_ratio']:.2f} | "
                f"{m['cumulative_return']:.2%} |"
            )

    lines += [
        "",
        f"## 结论",
        "",
        conclusion,
        "",
        "## 图表",
        "",
        "- ![多空组合累计收益](long_short_curve.png)",
        "- ![分层收益对比](stratified_returns.png)",
        "",
        "---",
        "*Generated by momentum-backtest*",
    ]

    path = OUTPUT_DIR / "summary.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved: {path}")


def main():
    """主流程：加载 → 计算指标 → 绘图 → 写总结。"""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading backtest results...")
    group_df, ls_df = load_backtest_results()
    print(f"  {len(group_df)} months, columns: {list(group_df.columns)}")

    print("\nComputing performance metrics...")
    metrics = compute_all_metrics(ls_df, group_df)

    ls = metrics["long_short"]
    print(f"  Annualized return: {ls['annualized_return']:.2%}")
    print(f"  Annualized volatility: {ls['annualized_volatility']:.2%}")
    print(f"  Sharpe ratio: {ls['sharpe_ratio']:.2f}")
    print(f"  Max drawdown: {ls['max_drawdown']:.2%}")

    print("\nGenerating charts...")
    plot_long_short_curve(ls_df)
    plot_stratified_returns(group_df)

    print("\nWriting summary...")
    write_summary(metrics, group_df)

    print(f"\nAll outputs saved to {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
