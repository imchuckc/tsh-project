# 中短线量化平台

A 股中短线量化选股平台。**Python 引擎**（数据采集 → 数据湖 → 因子 → 选股信号 → 回测 → AI）+ **FastAPI** 接口 + **React/TypeScript** 复盘看板。仅产出选股名单与盘中预警，不自动下单。

## 架构

```
React + TypeScript 前端 (复盘看板)
        │  HTTP / WebSocket
FastAPI (Python, 暴露引擎能力)
        │
Python 引擎: tushare 采集 → Parquet/DuckDB 数据湖 → 因子 → 回测 → AI(预留)
```

## 技术栈 (2026 SOTA)

- 引擎: `uv` `polars` `duckdb` `pyarrow` `tushare` `ferro-ta` `vectorbt`
- 接口: `fastapi` `uvicorn`
- 前端: `Vite` `React` `TypeScript` `Tailwind` `shadcn/ui` `ECharts`/`lightweight-charts`
- 工具: `ruff` `pytest` `loguru` `pydantic-settings` `typer`

## 快速开始

```bash
# 1. 安装引擎依赖 (uv 自动建虚拟环境)
uv sync

# 2. 配置 token (.env)
#    TUSHARE_TOKEN=你的token

# 3. 自检
uv run quant doctor

# 4. 采集数据 (后续实现)
uv run quant ingest daily --backfill-days 365

# 5. 启动 API (后续实现)
uv run uvicorn quant.api.app:app --reload

# 6. 启动前端 (后续实现)
cd frontend && pnpm install && pnpm dev
```

## 数据权限说明

免费起步 (120 积分): `daily` 日线 (50次/分) + 免费实时爬虫 `realtime_list/quote`。
`daily_basic`/`adj_factor` 受 1次/小时限制, 仅每日增量。升级 5000 积分后解锁资金流/龙虎榜/概念/筹码/因子。

数据来源: Tushare 数据。
