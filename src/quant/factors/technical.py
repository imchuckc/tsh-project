"""技术指标因子。

- 滚动类 (均线/动量/波动/量能) 用 polars 表达式 + .over(ts_code) 向量化, 快。
- 复杂类 (RSI/MACD/ATR) 用 ferro-ta (Rust 内核, TA-Lib 兼容) 按股票分组计算。
价格默认用后复权 adj_close, 保证序列连续。
"""
from __future__ import annotations

import ferro_ta as fta
import polars as pl

from quant.logging import get_logger

log = get_logger()


def add_rolling_features(df: pl.DataFrame, price: str = "adj_close") -> pl.DataFrame:
    """向量化滚动特征: 均线、动量、量能、波动、乖离。"""
    df = df.sort(["ts_code", "trade_date"])
    # 第一步: 均线 / 量均 / 动量 / 日收益
    df = df.with_columns(
        pl.col(price).rolling_mean(5).over("ts_code").alias("ma5"),
        pl.col(price).rolling_mean(10).over("ts_code").alias("ma10"),
        pl.col(price).rolling_mean(20).over("ts_code").alias("ma20"),
        pl.col(price).rolling_mean(60).over("ts_code").alias("ma60"),
        pl.col("vol").rolling_mean(5).over("ts_code").alias("vol_ma5"),
        pl.col("vol").rolling_mean(20).over("ts_code").alias("vol_ma20"),
        (pl.col(price) / pl.col(price).shift(5).over("ts_code") - 1).alias("ret_5"),
        (pl.col(price) / pl.col(price).shift(10).over("ts_code") - 1).alias("ret_10"),
        (pl.col(price) / pl.col(price).shift(20).over("ts_code") - 1).alias("ret_20"),
        (pl.col(price) / pl.col(price).shift(1).over("ts_code") - 1).alias("ret_1"),
    )
    # 第二步: 量比代理、波动率、均线乖离、是否多头排列
    df = df.with_columns(
        (pl.col("vol") / pl.col("vol_ma5")).alias("vol_ratio_proxy"),
        pl.col("ret_1").rolling_std(20).over("ts_code").alias("volatility_20"),
        ((pl.col(price) - pl.col("ma20")) / pl.col("ma20")).alias("bias20"),
        (
            (pl.col("ma5") > pl.col("ma10"))
            & (pl.col("ma10") > pl.col("ma20"))
        ).cast(pl.Int8).alias("ma_bull"),
        # 距 N 日最高的比例 (突破强度)
        (pl.col(price) / pl.col(price).rolling_max(20).over("ts_code")).alias("close_to_high20"),
    )
    return df


def _ta_group(g: pl.DataFrame) -> pl.DataFrame:
    """单只股票: 用 ferro-ta 计算 RSI/MACD/ATR。"""
    g = g.sort("trade_date")
    n = g.height
    close = g["adj_close"].to_numpy().astype("float64")
    high = g["adj_high"].to_numpy().astype("float64")
    low = g["adj_low"].to_numpy().astype("float64")
    try:
        rsi14 = fta.RSI(close, timeperiod=14)
        dif, dea, hist = fta.MACD(close)
        atr14 = fta.ATR(high, low, close, timeperiod=14)
    except Exception:
        # 历史过短等情况, 填空
        nan = [None] * n
        rsi14 = dif = dea = hist = atr14 = nan
    return g.with_columns(
        pl.Series("rsi14", rsi14, dtype=pl.Float64),
        pl.Series("macd_dif", dif, dtype=pl.Float64),
        pl.Series("macd_dea", dea, dtype=pl.Float64),
        pl.Series("macd_hist", hist, dtype=pl.Float64),
        pl.Series("atr14", atr14, dtype=pl.Float64),
    )


def add_ta_indicators(df: pl.DataFrame) -> pl.DataFrame:
    """按股票分组计算 ferro-ta 指标 (RSI/MACD/ATR)。"""
    return df.group_by("ts_code", maintain_order=True).map_groups(_ta_group)


def add_all_technical(df: pl.DataFrame, price: str = "adj_close") -> pl.DataFrame:
    """一次性叠加全部技术指标。"""
    df = add_rolling_features(df, price=price)
    df = add_ta_indicators(df)
    log.info(f"技术指标完成: {df.height} 行, {len(df.columns)} 列")
    return df
