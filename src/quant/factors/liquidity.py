"""流动性因子: 成交额均值, 并合并 daily_basic 的换手率/量比/估值/市值 (有权限时)。"""
from __future__ import annotations

import polars as pl

# daily_basic 中关注的字段 (免费档可能缺失)
_BASIC_COLS = [
    "turnover_rate",
    "turnover_rate_f",
    "volume_ratio",
    "pe",
    "pe_ttm",
    "pb",
    "total_mv",
    "circ_mv",
]


def add_amount_liquidity(df: pl.DataFrame) -> pl.DataFrame:
    """基于 daily 的成交额流动性 (5/20 日均额)。"""
    df = df.sort(["ts_code", "trade_date"])
    return df.with_columns(
        pl.col("amount").rolling_mean(5).over("ts_code").alias("amount_ma5"),
        pl.col("amount").rolling_mean(20).over("ts_code").alias("amount_ma20"),
    )


def attach_daily_basic(df: pl.DataFrame, basic: pl.DataFrame) -> pl.DataFrame:
    """左连接 daily_basic 的换手/量比/估值/市值字段。"""
    if basic.is_empty():
        return df
    cols = ["ts_code", "trade_date"] + [c for c in _BASIC_COLS if c in basic.columns]
    return df.join(basic.select(cols), on=["ts_code", "trade_date"], how="left")
