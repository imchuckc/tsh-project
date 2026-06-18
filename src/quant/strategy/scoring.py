"""多因子打分: 对横截面标准化后的因子加权合成综合分。

默认权重面向中短线: 动量 + 量能放大 + 突破 + 低波动, 并对 RSI 超买减分。
权重可外部覆盖, 便于回测调参。
"""
from __future__ import annotations

import polars as pl

# 因子(标准化列) -> 权重
DEFAULT_WEIGHTS: dict[str, float] = {
    "ret_20_z": 0.25,  # 中期动量
    "ret_5_z": 0.15,  # 短期动量
    "vol_ratio_proxy_z": 0.20,  # 量能放大
    "close_to_high20_z": 0.15,  # 突破强度
    "macd_hist_z": 0.10,  # MACD 动能
    "volatility_20_z": -0.15,  # 低波动加分 (负权重)
}

MA_BULL_BONUS = 0.10  # 多头排列加分
RSI_OVERBOUGHT = 80.0  # RSI 超买阈值
RSI_PENALTY = 0.20  # 超买减分


def composite_score(
    df: pl.DataFrame, weights: dict[str, float] | None = None
) -> pl.DataFrame:
    """计算综合分 score。缺失因子列自动跳过。"""
    weights = weights or DEFAULT_WEIGHTS
    expr = pl.lit(0.0)
    for col, w in weights.items():
        if col in df.columns:
            expr = expr + pl.col(col).fill_null(0.0) * w
    if "ma_bull" in df.columns:
        expr = expr + pl.col("ma_bull").fill_null(0).cast(pl.Float64) * MA_BULL_BONUS
    if "rsi14" in df.columns:
        expr = expr - (pl.col("rsi14").fill_null(50.0) > RSI_OVERBOUGHT).cast(pl.Float64) * RSI_PENALTY
    return df.with_columns(expr.alias("score"))
