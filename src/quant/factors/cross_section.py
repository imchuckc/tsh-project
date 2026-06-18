"""横截面处理: 按交易日做去极值、标准化、排名、行业中性化。

中短线选股靠横截面比较 (同一天哪些股票更强), 因此所有处理按 trade_date 分组。
"""
from __future__ import annotations

import polars as pl

_DATE = "trade_date"


def cs_winsorize(df: pl.DataFrame, cols: list[str], k: float = 3.0) -> pl.DataFrame:
    """按日去极值: 截断到 [mean - k*std, mean + k*std]。"""
    exprs = []
    for c in cols:
        mean = pl.col(c).mean().over(_DATE)
        std = pl.col(c).std().over(_DATE)
        exprs.append(
            pl.col(c).clip(mean - k * std, mean + k * std).alias(c)
        )
    return df.with_columns(exprs)


def cs_zscore(df: pl.DataFrame, cols: list[str], suffix: str = "_z") -> pl.DataFrame:
    """按日 zscore 标准化, 生成 {col}{suffix} 列。"""
    exprs = [
        ((pl.col(c) - pl.col(c).mean().over(_DATE)) / pl.col(c).std().over(_DATE)).alias(
            f"{c}{suffix}"
        )
        for c in cols
    ]
    return df.with_columns(exprs)


def cs_rank(df: pl.DataFrame, cols: list[str], suffix: str = "_rank") -> pl.DataFrame:
    """按日百分位排名 (0~1, 越大越靠前), 生成 {col}{suffix} 列。"""
    exprs = [
        (pl.col(c).rank(method="average").over(_DATE) / pl.col(c).count().over(_DATE)).alias(
            f"{c}{suffix}"
        )
        for c in cols
    ]
    return df.with_columns(exprs)


def neutralize_industry(df: pl.DataFrame, col: str, industry_col: str = "industry") -> pl.DataFrame:
    """行业中性化: 减去 (交易日, 行业) 组均值。生成 {col}_ind 列。"""
    if industry_col not in df.columns:
        return df.with_columns(pl.col(col).alias(f"{col}_ind"))
    return df.with_columns(
        (pl.col(col) - pl.col(col).mean().over([_DATE, industry_col])).alias(f"{col}_ind")
    )
