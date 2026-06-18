"""盘中异动预警: 基于免费实时全市场列表, 识别放量/异动/涨停等。"""
from __future__ import annotations

import polars as pl

from quant.data.client import RealtimeError, get_client
from quant.logging import get_logger

log = get_logger()


def scan_alerts(top_n: int = 30) -> pl.DataFrame:
    """扫描盘中异动: 按 量比×涨幅 综合异动度排序。

    数据源为免费东财实时列表 (不稳定), 失败返回空表。
    """
    try:
        rt = get_client().realtime_list()
    except RealtimeError as e:
        log.warning(f"实时源不可用, 跳过异动扫描: {e}")
        return pl.DataFrame()

    # 统一列名为小写, 容错不同字段
    rt = rt.rename({c: c.lower() for c in rt.columns})
    needed = {"ts_code", "name", "price", "pct_change", "vol_ratio", "turnover_rate"}
    if not needed.issubset(set(rt.columns)):
        log.warning(f"实时列表字段不完整: {rt.columns}")
        return pl.DataFrame()

    df = rt.with_columns(
        pl.col("pct_change").cast(pl.Float64, strict=False),
        pl.col("vol_ratio").cast(pl.Float64, strict=False),
        pl.col("turnover_rate").cast(pl.Float64, strict=False),
    )
    # 异动度 = 量比 * (1 + |涨幅|/10); 标记类型
    df = df.with_columns(
        (pl.col("vol_ratio").fill_null(0) * (1 + pl.col("pct_change").abs().fill_null(0) / 10)).alias(
            "anomaly"
        ),
        pl.when(pl.col("pct_change") >= 9.8)
        .then(pl.lit("涨停"))
        .when(pl.col("vol_ratio") >= 3)
        .then(pl.lit("放量"))
        .when(pl.col("pct_change") <= -9.8)
        .then(pl.lit("跌停"))
        .otherwise(pl.lit("异动"))
        .alias("tag"),
    )
    cols = ["ts_code", "name", "price", "pct_change", "vol_ratio", "turnover_rate", "tag", "anomaly"]
    return df.select([c for c in cols if c in df.columns]).sort("anomaly", descending=True).head(top_n)
