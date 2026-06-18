"""交易成本模型 (A股)。"""
from __future__ import annotations

from quant.config import get_settings


def round_trip_cost() -> float:
    """单次买入+卖出的总成本率 (双边佣金 + 印花税(卖) + 双边滑点)。"""
    s = get_settings()
    return s.commission_rate * 2 + s.stamp_duty_rate + s.slippage_rate * 2


def turnover_cost(turnover: float) -> float:
    """给定换手率 (0~1) 的成本: 换手越高成本越高。"""
    return turnover * round_trip_cost()
