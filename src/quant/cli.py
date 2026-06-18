"""命令行入口 (typer)。

用法示例:
    uv run quant version
    uv run quant ingest daily --backfill-days 365
    uv run quant screen
"""
from __future__ import annotations

import typer

from quant import __version__

app = typer.Typer(
    name="quant",
    help="A股中短线量化平台 CLI",
    no_args_is_help=True,
    add_completion=False,
)


@app.command()
def version() -> None:
    """显示版本。"""
    typer.echo(f"quant {__version__}")


@app.command()
def doctor() -> None:
    """自检: 检查配置与数据目录。"""
    from quant.config import get_settings

    s = get_settings()
    s.ensure_dirs()
    token_ok = "已配置" if s.tushare_token else "缺失"
    typer.echo(f"TUSHARE_TOKEN: {token_ok}")
    typer.echo(f"数据目录: {s.data_dir}")
    typer.echo("数据目录已就绪。")


# ---------- ingest 子命令 ----------
ingest_app = typer.Typer(help="数据采集", no_args_is_help=True)
app.add_typer(ingest_app, name="ingest")


@ingest_app.command("stock-basic")
def ingest_stock_basic_cmd() -> None:
    """采集股票基础信息。"""
    from quant.data.ingest import ingest_stock_basic

    n = ingest_stock_basic()
    typer.echo(f"完成: {n} 只股票")


@ingest_app.command("backfill")
def ingest_backfill_cmd(
    days: int = typer.Option(365, help="回填最近 N 个自然日"),
    overwrite: bool = typer.Option(False, help="覆盖已有分区"),
) -> None:
    """回填 daily 历史。"""
    from quant.data.ingest import ingest_backfill

    r = ingest_backfill(days=days, overwrite=overwrite)
    typer.echo(f"完成: {r}")


@ingest_app.command("eod")
def ingest_eod_cmd(
    trade_date: str = typer.Option("", help="指定交易日 YYYYMMDD, 留空为最近交易日"),
) -> None:
    """盘后例行: daily + daily_basic + adj_factor。"""
    from quant.data.ingest import ingest_eod

    r = ingest_eod(trade_date or None)
    typer.echo(f"完成: {r}")


@app.command()
def status() -> None:
    """数据湖覆盖情况。"""
    from quant.storage import lake

    for ds in ("daily", "daily_basic", "adj_factor"):
        typer.echo(lake.coverage(ds))


@app.command("build-factors")
def build_factors_cmd(
    start: str = typer.Option("", help="起始日 YYYYMMDD"),
    end: str = typer.Option("", help="结束日 YYYYMMDD"),
) -> None:
    """构建因子 Feature Store。"""
    from quant.factors.pipeline import build_features

    df = build_features(start or None, end or None)
    typer.echo(f"完成: {df.height} 行, {len(df.columns)} 列")


@app.command()
def screen(
    trade_date: str = typer.Option("", help="交易日 YYYYMMDD, 留空为最新"),
    top_n: int = typer.Option(20, help="取前 N 只"),
) -> None:
    """生成每日候选名单 (荐股)。"""
    from quant.signals.daily_picks import generate_daily_picks

    picks = generate_daily_picks(trade_date or None, top_n=top_n)
    if picks.is_empty():
        typer.echo("无结果 (请先 ingest + build-factors)")
        return
    with __import__("polars").Config(tbl_rows=top_n, tbl_cols=12):
        typer.echo(picks)


@app.command()
def alerts(top_n: int = typer.Option(30, help="取前 N 只异动")) -> None:
    """盘中异动扫描 (免费实时源)。"""
    from quant.signals.alerts import scan_alerts

    df = scan_alerts(top_n=top_n)
    typer.echo("实时源不可用或无异动" if df.is_empty() else df)


if __name__ == "__main__":
    app()
