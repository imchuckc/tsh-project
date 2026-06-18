"""FastAPI 应用: 复盘看板后端接口。

启动: uv run uvicorn quant.api.app:app --reload --port 8000
"""
from __future__ import annotations

import math
from typing import Any

import polars as pl
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from quant.backtest.engine import run_backtest
from quant.signals.alerts import scan_alerts
from quant.signals.daily_picks import latest_picks
from quant.storage import lake
from quant.strategy import screener

app = FastAPI(title="中短线量化平台 API", version="0.1.0")

# 允许前端 (Vite 默认 5173) 跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _clean(v: Any) -> Any:
    """JSON 不支持 NaN/Inf, 统一转 None。"""
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    return v


def _records(df: pl.DataFrame) -> list[dict]:
    return [{k: _clean(v) for k, v in row.items()} for row in df.to_dicts()]


def _basic_map() -> pl.DataFrame:
    """股票基础信息 (ts_code -> name/industry); 快照缺失时返回空表。"""
    sb = lake.read_snapshot("stock_basic")
    if sb.is_empty():
        return pl.DataFrame()
    keep = [c for c in ("ts_code", "name", "industry") if c in sb.columns]
    return sb.select(keep)


def _attach_names(df: pl.DataFrame) -> pl.DataFrame:
    """给含 ts_code 的结果补充 name/industry 列。"""
    basic = _basic_map()
    if basic.is_empty() or df.is_empty():
        return df
    drop = [c for c in ("name", "industry") if c in df.columns]
    if drop:
        df = df.drop(drop)
    return df.join(basic, on="ts_code", how="left")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/coverage")
def coverage() -> dict:
    feats = lake.read_features()
    latest = feats.get_column("trade_date").max() if not feats.is_empty() else None
    return {
        "datasets": [lake.coverage(d) for d in ("daily", "daily_basic", "adj_factor")],
        "feature_rows": feats.height,
        "latest_date": latest,
    }


@app.get("/api/picks")
def picks(date: str = Query("", description="YYYYMMDD"), top_n: int = 20) -> dict:
    df = screener.screen(trade_date=date or None, top_n=top_n)
    df = _attach_names(df)
    return {"trade_date": (df.get_column("trade_date")[0] if not df.is_empty() else None),
            "items": _records(df)}


def _stock_meta(ts_code: str) -> dict:
    """从 stock_basic 快照取单只股票基础信息。"""
    basic = lake.read_snapshot("stock_basic")
    if basic.is_empty():
        return {}
    row = basic.filter(pl.col("ts_code") == ts_code)
    if row.is_empty():
        return {}
    return {k: _clean(v) for k, v in row.to_dicts()[0].items()}


@app.get("/api/search")
def search(q: str = Query("", description="代码或名称关键词"), limit: int = 30) -> dict:
    """股票搜索: 按 ts_code / symbol / name / 行业 模糊匹配。"""
    basic = lake.read_snapshot("stock_basic")
    if basic.is_empty():
        return {"items": []}
    if not q:
        return {"items": _records(basic.head(limit))}
    ql = q.strip().lower()
    cols = [c for c in ("ts_code", "symbol", "name", "industry") if c in basic.columns]
    mask = pl.lit(False)
    for c in cols:
        mask = mask | pl.col(c).cast(pl.Utf8).str.to_lowercase().str.contains(ql, literal=True)
    out = basic.filter(mask).head(limit)
    return {"items": _records(out)}


@app.get("/api/stock/{ts_code}")
def stock_detail(ts_code: str) -> dict:
    """个股完整快照: 基础信息 + 最新交易日全字段 (行情/因子/技术指标)。"""
    meta = _stock_meta(ts_code)
    df = lake.read_features(ts_code=ts_code)
    if df.is_empty():
        return {"ts_code": ts_code, "meta": meta, "latest": {}}
    latest = df.sort("trade_date").tail(1).to_dicts()[0]
    latest = {k: _clean(v) for k, v in latest.items()}
    return {"ts_code": ts_code, "name": meta.get("name", ""), "meta": meta, "latest": latest}


@app.get("/api/stock/{ts_code}/bars")
def bars(ts_code: str, limit: int = 0) -> dict:
    """个股 K 线 + 全部数据点。limit=0 返回全部历史。"""
    df = lake.read_features(ts_code=ts_code)
    if df.is_empty():
        return {"ts_code": ts_code, "bars": []}
    df = df.sort("trade_date")
    if limit and limit > 0:
        df = df.tail(limit)
    meta = _stock_meta(ts_code)
    return {
        "ts_code": ts_code,
        "name": meta.get("name", ""),
        "meta": meta,
        "columns": df.columns,
        "bars": _records(df),
    }


@app.get("/api/backtest")
def backtest(top_k: int = 20, horizon: int = 5) -> dict:
    return run_backtest(top_k=top_k, horizon=horizon)


@app.get("/api/alerts")
def alerts(top_n: int = 30) -> dict:
    df = scan_alerts(top_n=top_n)
    return {"items": _records(df)}


@app.get("/api/factors/distribution")
def factor_distribution(factor: str = "turnover_rate", bins: int = 12) -> dict:
    feats = lake.read_features()
    if feats.is_empty() or factor not in feats.columns:
        return {"factor": factor, "bins": []}
    latest = feats.get_column("trade_date").max()
    col = (
        feats.filter(pl.col("trade_date") == latest)
        .get_column(factor)
        .fill_nan(None)
        .drop_nulls()
    )
    if len(col) == 0:
        return {"factor": factor, "bins": []}
    lo, hi = col.min(), col.max()
    if lo == hi:
        return {"factor": factor, "bins": [{"x": float(lo), "count": len(col)}]}
    width = (hi - lo) / bins
    out = []
    for i in range(bins):
        left = lo + i * width
        right = left + width
        cnt = col.filter((col >= left) & (col < right)).len() if i < bins - 1 else col.filter(col >= left).len()
        out.append({"x": round(left, 4), "count": int(cnt)})
    return {"factor": factor, "latest_date": latest, "bins": out}
