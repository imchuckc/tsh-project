"""每日候选名单: 生成并持久化。"""
from __future__ import annotations

import polars as pl

from quant.config import get_settings
from quant.logging import get_logger
from quant.storage import lake
from quant.strategy import screener

log = get_logger()


def _picks_dir():
    d = get_settings().data_dir / "picks"
    d.mkdir(parents=True, exist_ok=True)
    return d


def generate_daily_picks(trade_date: str | None = None, top_n: int = 20) -> pl.DataFrame:
    """生成每日候选名单并落地到 data/picks/{date}.parquet。"""
    picks = screener.screen(trade_date=trade_date, top_n=top_n)
    if picks.is_empty():
        return picks
    td = picks.get_column("trade_date")[0]
    picks = picks.with_row_index("rank", offset=1)
    picks.write_parquet(_picks_dir() / f"{td}.parquet")
    log.info(f"每日名单已保存: {td} ({picks.height} 只)")
    return picks


def load_picks(trade_date: str) -> pl.DataFrame:
    """读取已保存的某日名单。"""
    p = _picks_dir() / f"{trade_date}.parquet"
    return pl.read_parquet(p) if p.exists() else pl.DataFrame()


def latest_picks() -> pl.DataFrame:
    """读取最近一期名单; 不存在则即时生成。"""
    files = sorted(_picks_dir().glob("*.parquet"))
    if files:
        return pl.read_parquet(files[-1])
    feats = lake.read_features()
    if feats.is_empty():
        return pl.DataFrame()
    return generate_daily_picks()
