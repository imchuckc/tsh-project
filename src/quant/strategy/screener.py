"""中短线选股: 股票池过滤 + 多因子打分 + 排名取 Top N。"""
from __future__ import annotations

import polars as pl

from quant.logging import get_logger
from quant.storage import lake
from quant.strategy import scoring

log = get_logger()

# 流动性下限: daily.amount 单位为千元, 5日均额 >= 5000万 (=50000千元)
MIN_AMOUNT_MA5 = 50_000.0
LIMIT_UP_PCT = 9.8  # 当日涨幅超过则视为接近涨停, 隔日难买入


def universe_filter(df: pl.DataFrame) -> pl.DataFrame:
    """剔除: 历史不足/低流动性/ST/当日涨停。"""
    f = df.filter(
        pl.col("ma20").is_not_null()
        & pl.col("rsi14").is_not_null()
        & pl.col("ret_20").is_not_null()
    )
    if "amount_ma5" in f.columns:
        f = f.filter(pl.col("amount_ma5") >= MIN_AMOUNT_MA5)
    if "name" in f.columns:
        f = f.filter(~pl.col("name").str.contains("ST"))
    if "pct_chg" in f.columns:
        f = f.filter(pl.col("pct_chg") < LIMIT_UP_PCT)
    return f


_OUT_COLS = [
    "ts_code", "name", "industry", "trade_date", "close", "pct_chg",
    "ret_5", "ret_20", "rsi14", "vol_ratio_proxy", "turnover_rate", "score",
]


def screen(
    trade_date: str | None = None,
    top_n: int = 20,
    weights: dict[str, float] | None = None,
) -> pl.DataFrame:
    """对指定 (默认最新) 交易日选股, 返回 Top N。"""
    feats = lake.read_features()
    if feats.is_empty():
        log.warning("Feature Store 为空, 请先 build-factors")
        return feats
    if trade_date is None:
        trade_date = feats.get_column("trade_date").max()
    day = feats.filter(pl.col("trade_date") == trade_date)
    day = universe_filter(day)
    day = scoring.composite_score(day, weights)
    cols = [c for c in _OUT_COLS if c in day.columns]
    result = day.select(cols).sort("score", descending=True).head(top_n)
    log.info(f"选股 {trade_date}: 候选池 {day.height} -> Top {result.height}")
    return result
