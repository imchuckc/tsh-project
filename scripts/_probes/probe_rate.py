# -*- coding: utf-8 -*-
"""Probe whole-market fetch capability and daily() rate limit.

Answers two questions:
1. Does daily(trade_date=X) return the WHOLE market in one call?
2. How many daily() calls can we make before getting throttled (free 120 tier)?
"""
import os
import time

import tushare as ts


def load_token() -> str:
    """Read TUSHARE_TOKEN from .env or environment."""
    token = os.environ.get("TUSHARE_TOKEN")
    if token:
        return token.strip()
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    with open(env_path, "r", encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("TUSHARE_TOKEN="):
                return line.split("=", 1)[1].strip()
    raise RuntimeError("TUSHARE_TOKEN not found")


def main():
    pro = ts.pro_api(load_token())

    # --- Test 1: whole market for a single trading day in ONE call ---
    print("=== Test 1: whole market in one call (daily by trade_date) ===")
    try:
        df = pro.daily(trade_date="20260617")
        print(f"trade_date=20260617 -> rows={len(df)} (≈ number of listed stocks that day)")
        if len(df):
            print(df.head(3).to_string(index=False))
    except Exception as exc:  # noqa: BLE001
        print(f"FAILED: {str(exc).splitlines()[0]}")

    # --- Test 2: rate limit probe (rapid consecutive calls) ---
    print("\n=== Test 2: daily() rate-limit probe (0.3s apart) ===")
    dates = ["20260617", "20260616", "20260615", "20260612",
             "20260611", "20260610", "20260609", "20260605",
             "20260604", "20260603", "20260602", "20260601"]
    success = 0
    t_start = time.time()
    for d in dates:
        t0 = time.time()
        try:
            df = pro.daily(trade_date=d)
            success += 1
            print(f"[OK ] {d} rows={len(df):<5} ({time.time()-t0:.1f}s)")
        except Exception as exc:  # noqa: BLE001
            print(f"[FAIL] {d} -> {str(exc).splitlines()[0][:70]}")
            break
        time.sleep(0.3)
    elapsed = time.time() - t_start
    print(f"\nSucceeded {success} consecutive daily() calls in {elapsed:.1f}s before stop/limit.")


if __name__ == "__main__":
    main()
