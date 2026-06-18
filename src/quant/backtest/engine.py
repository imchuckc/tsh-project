"""向量化回测引擎: 按周期调仓持有 Top-K, 扣交易成本, 对比等权基准。"""
from __future__ import annotations

import polars as pl

from quant.backtest import costs
from quant.backtest.metrics import summarize
from quant.logging import get_logger
from quant.storage import lake
from quant.strategy import scoring, screener

log = get_logger()


def _forward_returns(panel: pl.DataFrame, horizon: int, price: str = "adj_close") -> pl.DataFrame:
    """每只股票 t -> t+horizon 的前向收益。"""
    panel = panel.sort(["ts_code", "trade_date"])
    return panel.with_columns(
        (pl.col(price).shift(-horizon).over("ts_code") / pl.col(price) - 1).alias("fwd_ret")
    )


def run_backtest(
    top_k: int = 20, horizon: int = 5, weights: dict[str, float] | None = None
) -> dict:
    """Top-K 周期调仓回测。

    每隔 horizon 个交易日按综合分选 Top-K 等权持有, 持有 horizon 日, 扣往返成本。
    基准 = 当日可选池等权收益。
    """
    feats = lake.read_features()
    if feats.is_empty():
        return {"error": "Feature Store 为空, 请先 build-factors"}

    feats = _forward_returns(feats, horizon)
    feats = scoring.composite_score(feats, weights)
    feats = screener.universe_filter(feats)

    all_dates = sorted(feats.get_column("trade_date").unique().to_list())
    rebal_dates = all_dates[::horizon]
    rt_cost = costs.round_trip_cost()

    nav, bench = 1.0, 1.0
    navs: list[float] = []
    benchs: list[float] = []
    dates: list[str] = []
    rets: list[float] = []

    for d in rebal_dates:
        day = feats.filter(pl.col("trade_date") == d).drop_nulls("fwd_ret")
        if day.height == 0:
            continue
        picks = day.sort("score", descending=True).head(top_k)
        port_ret = picks.get_column("fwd_ret").mean()
        market_ret = day.get_column("fwd_ret").mean()
        if port_ret is None or market_ret is None:
            continue
        port_ret -= rt_cost  # 每次全换仓, 扣一次往返成本

        navs.append(round(nav, 4))
        benchs.append(round(bench, 4))
        dates.append(d)
        nav *= 1 + port_ret
        bench *= 1 + market_ret
        rets.append(port_ret)

    # 收盘点
    if dates:
        dates.append(all_dates[-1])
        navs.append(round(nav, 4))
        benchs.append(round(bench, 4))

    ppy = 250 / horizon
    m = summarize(navs, rets, ppy)
    log.info(f"回测完成: top_k={top_k} horizon={horizon} 周期数={len(rets)} 年化={m['annual_return']}")
    return {
        "dates": dates,
        "nav": navs,
        "benchmark": benchs,
        "metrics": m,
        "params": {"top_k": top_k, "horizon": horizon},
    }
