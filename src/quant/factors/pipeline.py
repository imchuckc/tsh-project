"""Feature Store 构建管线: 原始数据 -> 因子 -> 标准化 -> 落地。"""
from __future__ import annotations

import polars as pl

from quant.factors import cross_section as cs
from quant.factors import liquidity, technical
from quant.logging import get_logger
from quant.storage import lake

log = get_logger()

# 进入横截面标准化的核心因子 (存在才处理)
_CORE_FACTORS = [
    "ret_5",
    "ret_10",
    "ret_20",
    "rsi14",
    "macd_hist",
    "vol_ratio_proxy",
    "bias20",
    "volatility_20",
    "close_to_high20",
    "turnover_rate",
    "circ_mv",
]


def build_features(start_date: str | None = None, end_date: str | None = None) -> pl.DataFrame:
    """构建全市场因子面板并写入 Feature Store。"""
    panel = lake.read_daily_adjusted(start_date, end_date)
    if panel.is_empty():
        log.warning("daily 数据为空, 无法构建因子")
        return panel
    log.info(f"读取日线面板: {panel.height} 行")

    # 技术指标 + 流动性
    panel = technical.add_all_technical(panel)
    panel = liquidity.add_amount_liquidity(panel)

    # 合并 daily_basic (换手/量比/估值/市值), 有则用
    basic = lake.read_dataset("daily_basic", start_date, end_date)
    if not basic.is_empty():
        panel = liquidity.attach_daily_basic(panel, basic)
        log.info("已合并 daily_basic 字段")

    # 合并行业/名称 (来自 stock_basic 快照)
    sb = lake.read_snapshot("stock_basic")
    if not sb.is_empty():
        keep = [c for c in ("ts_code", "name", "industry", "market") if c in sb.columns]
        panel = panel.join(sb.select(keep), on="ts_code", how="left")

    # 关键: 将 NaN (指标预热期) 转为 null, 否则会污染横截面均值/标准差
    panel = panel.with_columns(pl.col(pl.Float64).fill_nan(None))

    # 横截面标准化 (按交易日)
    present = [f for f in _CORE_FACTORS if f in panel.columns]
    panel = cs.cs_winsorize(panel, present)
    panel = cs.cs_zscore(panel, present)
    panel = cs.cs_rank(panel, present)

    lake.write_features(panel)
    log.info(f"Feature Store 写入完成: {panel.height} 行, {len(panel.columns)} 列")
    return panel
