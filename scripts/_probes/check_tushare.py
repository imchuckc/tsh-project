# -*- coding: utf-8 -*-
"""Tushare connectivity & data reliability check.

This script verifies:
1. Token validity and API connectivity.
2. Which common interfaces are accessible with the current credit level.
3. Basic data sanity (row counts, latest trade date, null ratio).
"""
import os
import time

import tushare as ts


def load_token() -> str:
    """Read TUSHARE_TOKEN from .env (simple parser, no extra deps)."""
    token = os.environ.get("TUSHARE_TOKEN")
    if token:
        return token.strip()
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    with open(env_path, "r", encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("TUSHARE_TOKEN="):
                return line.split("=", 1)[1].strip()
    raise RuntimeError("TUSHARE_TOKEN not found")


def run_case(name, fn):
    """Run a single interface call and print a short health report."""
    t0 = time.time()
    try:
        df = fn()
        cost = time.time() - t0
        rows = 0 if df is None else len(df)
        null_ratio = 0.0
        if rows:
            null_ratio = df.isna().mean().mean()  # average null ratio across cells
        flag = "OK " if rows > 0 else "EMPTY"
        print(f"[{flag}] {name:<14} rows={rows:<6} null={null_ratio:5.1%} {cost:4.1f}s")
        return rows > 0
    except Exception as exc:  # noqa: BLE001 - report any API/permission error
        cost = time.time() - t0
        msg = str(exc).splitlines()[0][:80]
        print(f"[FAIL] {name:<14} {cost:4.1f}s -> {msg}")
        return False


def main():
    pro = ts.pro_api(load_token())
    print("=== Tushare data reliability check ===\n")

    # Common free / low-credit interfaces
    run_case("stock_basic", lambda: pro.stock_basic(
        exchange="", list_status="L",
        fields="ts_code,name,industry,area,list_date"))
    run_case("trade_cal", lambda: pro.trade_cal(
        exchange="SSE", start_date="20260101", end_date="20260618"))
    run_case("daily", lambda: pro.daily(ts_code="000001.SZ",
        start_date="20260101", end_date="20260618"))
    run_case("daily_basic", lambda: pro.daily_basic(ts_code="000001.SZ",
        start_date="20260101", end_date="20260618"))
    run_case("index_daily", lambda: pro.index_daily(ts_code="000300.SH",
        start_date="20260101", end_date="20260618"))

    # Higher-credit interfaces (may fail without enough points)
    run_case("fina_indicator", lambda: pro.fina_indicator(ts_code="000001.SZ",
        start_date="20240101", end_date="20260618"))
    run_case("moneyflow", lambda: pro.moneyflow(ts_code="000001.SZ",
        start_date="20260101", end_date="20260618"))
    run_case("bak_daily", lambda: pro.bak_daily(trade_date="20260616",
        fields="trade_date,ts_code,name,close,pct_change,turn_over,pe"))

    print("\nDone. OK = data returned, FAIL = error/insufficient credit.")


if __name__ == "__main__":
    main()
