"""绩效指标计算。"""
from __future__ import annotations

import math


def annualized_return(navs: list[float], periods_per_year: float) -> float:
    """年化收益率 (基于净值序列)。"""
    if len(navs) < 2 or navs[0] <= 0:
        return 0.0
    total = navs[-1] / navs[0]
    n_periods = len(navs) - 1
    if n_periods <= 0:
        return 0.0
    return total ** (periods_per_year / n_periods) - 1


def sharpe(period_returns: list[float], periods_per_year: float, rf: float = 0.0) -> float:
    """年化夏普比率。"""
    if len(period_returns) < 2:
        return 0.0
    mean = sum(period_returns) / len(period_returns)
    var = sum((r - mean) ** 2 for r in period_returns) / (len(period_returns) - 1)
    std = math.sqrt(var)
    if std == 0:
        return 0.0
    rf_per = rf / periods_per_year
    return (mean - rf_per) / std * math.sqrt(periods_per_year)


def max_drawdown(navs: list[float]) -> float:
    """最大回撤 (负值)。"""
    if not navs:
        return 0.0
    peak = navs[0]
    mdd = 0.0
    for v in navs:
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1)
    return mdd


def win_rate(period_returns: list[float]) -> float:
    """胜率 (正收益期占比)。"""
    if not period_returns:
        return 0.0
    wins = sum(1 for r in period_returns if r > 0)
    return wins / len(period_returns)


def summarize(navs: list[float], period_returns: list[float], periods_per_year: float) -> dict:
    """汇总绩效指标。"""
    return {
        "annual_return": round(annualized_return(navs, periods_per_year), 4),
        "sharpe": round(sharpe(period_returns, periods_per_year), 3),
        "max_drawdown": round(max_drawdown(navs), 4),
        "win_rate": round(win_rate(period_returns), 4),
        "periods": len(period_returns),
        "total_return": round(navs[-1] / navs[0] - 1, 4) if len(navs) >= 2 else 0.0,
    }
