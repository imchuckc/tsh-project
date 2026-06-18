"""数据湖存储层。

布局: 每个数据集按交易日一个 parquet 文件, 便于幂等写入与断点续传。
    data/raw/daily/20260617.parquet
    data/raw/daily_basic/20260617.parquet
    data/raw/adj_factor/20260617.parquet
    data/raw/stock_basic.parquet      (快照, 非分区)
查询统一走 DuckDB (对 parquet glob 直接 SQL)。
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import polars as pl

from quant.config import get_settings
from quant.logging import get_logger

log = get_logger()


# ---------- 分区路径 ----------
def _dataset_dir(dataset: str) -> Path:
    d = get_settings().raw_dir / dataset
    d.mkdir(parents=True, exist_ok=True)
    return d


def partition_path(dataset: str, trade_date: str) -> Path:
    return _dataset_dir(dataset) / f"{trade_date}.parquet"


def has_partition(dataset: str, trade_date: str) -> bool:
    """该交易日分区是否已存在 (用于幂等/断点续传)。"""
    return partition_path(dataset, trade_date).exists()


def write_partition(
    dataset: str, trade_date: str, df: pl.DataFrame, overwrite: bool = False
) -> bool:
    """写入单日分区。已存在且未 overwrite 则跳过, 返回是否实际写入。"""
    p = partition_path(dataset, trade_date)
    if p.exists() and not overwrite:
        return False
    df.write_parquet(p)
    return True


def list_partition_dates(dataset: str) -> list[str]:
    """已落地的交易日列表 (升序)。"""
    return sorted(f.stem for f in _dataset_dir(dataset).glob("*.parquet"))


# ---------- 快照 (非分区, 如 stock_basic) ----------
def write_snapshot(name: str, df: pl.DataFrame) -> None:
    get_settings().ensure_dirs()
    df.write_parquet(get_settings().raw_dir / f"{name}.parquet")


def read_snapshot(name: str) -> pl.DataFrame:
    p = get_settings().raw_dir / f"{name}.parquet"
    return pl.read_parquet(p) if p.exists() else pl.DataFrame()


# ---------- DuckDB 查询 ----------
def _glob(dataset: str) -> str | None:
    files = list(_dataset_dir(dataset).glob("*.parquet"))
    if not files:
        return None
    return str(_dataset_dir(dataset) / "*.parquet").replace("\\", "/")


def read_dataset(
    dataset: str,
    start_date: str | None = None,
    end_date: str | None = None,
    ts_code: str | None = None,
    columns: list[str] | None = None,
) -> pl.DataFrame:
    """跨分区读取一个数据集, 支持日期/代码过滤。"""
    glob = _glob(dataset)
    if glob is None:
        return pl.DataFrame()
    cols = ", ".join(columns) if columns else "*"
    where, params = [], []
    if start_date:
        where.append("trade_date >= ?")
        params.append(start_date)
    if end_date:
        where.append("trade_date <= ?")
        params.append(end_date)
    if ts_code:
        where.append("ts_code = ?")
        params.append(ts_code)
    sql = f"SELECT {cols} FROM read_parquet('{glob}')"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY trade_date"
    with duckdb.connect() as con:
        return con.execute(sql, params).pl()


def read_daily_adjusted(
    start_date: str | None = None,
    end_date: str | None = None,
    ts_code: str | None = None,
) -> pl.DataFrame:
    """读取日线并计算后复权价格 (adj_close = close * adj_factor)。

    adj_factor 缺失时 (免费档历史稀疏), 默认因子 1.0 (即未复权)。
    后复权序列连续, 适合计算 RSI/MACD 等技术指标。
    """
    daily_glob = _glob("daily")
    if daily_glob is None:
        return pl.DataFrame()
    adj_glob = _glob("adj_factor")

    where, params = [], []
    if start_date:
        where.append("d.trade_date >= ?")
        params.append(start_date)
    if end_date:
        where.append("d.trade_date <= ?")
        params.append(end_date)
    if ts_code:
        where.append("d.ts_code = ?")
        params.append(ts_code)
    where_sql = (" WHERE " + " AND ".join(where)) if where else ""

    if adj_glob is None:
        log.warning("adj_factor 分区为空, 后复权价格回退为未复权 (因子=1.0)")
        sql = f"""
            SELECT d.*, 1.0 AS adj_factor,
                   d.open AS adj_open, d.high AS adj_high,
                   d.low AS adj_low, d.close AS adj_close
            FROM read_parquet('{daily_glob}') d
            {where_sql}
            ORDER BY d.ts_code, d.trade_date
        """
    else:
        sql = f"""
            SELECT d.*, COALESCE(a.adj_factor, 1.0) AS adj_factor,
                   d.open  * COALESCE(a.adj_factor, 1.0) AS adj_open,
                   d.high  * COALESCE(a.adj_factor, 1.0) AS adj_high,
                   d.low   * COALESCE(a.adj_factor, 1.0) AS adj_low,
                   d.close * COALESCE(a.adj_factor, 1.0) AS adj_close
            FROM read_parquet('{daily_glob}') d
            LEFT JOIN read_parquet('{adj_glob}') a
              ON d.ts_code = a.ts_code AND d.trade_date = a.trade_date
            {where_sql}
            ORDER BY d.ts_code, d.trade_date
        """
    with duckdb.connect() as con:
        return con.execute(sql, params).pl()


_FEATURES_FILE = "panel.parquet"


def write_features(df: pl.DataFrame) -> None:
    """写入 Feature Store (整面板覆盖式写入)。"""
    s = get_settings()
    s.ensure_dirs()
    df.write_parquet(s.features_dir / _FEATURES_FILE)


def read_features(
    start_date: str | None = None,
    end_date: str | None = None,
    trade_date: str | None = None,
    ts_code: str | None = None,
) -> pl.DataFrame:
    """读取 Feature Store, 支持日期/代码过滤。"""
    path = get_settings().features_dir / _FEATURES_FILE
    if not path.exists():
        return pl.DataFrame()
    p = str(path).replace("\\", "/")
    where, params = [], []
    if trade_date:
        where.append("trade_date = ?")
        params.append(trade_date)
    if start_date:
        where.append("trade_date >= ?")
        params.append(start_date)
    if end_date:
        where.append("trade_date <= ?")
        params.append(end_date)
    if ts_code:
        where.append("ts_code = ?")
        params.append(ts_code)
    sql = f"SELECT * FROM read_parquet('{p}')"
    if where:
        sql += " WHERE " + " AND ".join(where)
    with duckdb.connect() as con:
        return con.execute(sql, params).pl()


def coverage(dataset: str) -> dict[str, str | int]:
    """数据集覆盖情况: 分区数、起止日期。"""
    dates = list_partition_dates(dataset)
    return {
        "dataset": dataset,
        "partitions": len(dates),
        "start": dates[0] if dates else "",
        "end": dates[-1] if dates else "",
    }
