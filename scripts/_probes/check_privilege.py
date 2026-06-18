"""
Tushare 权益探测脚本
逐个试探常用接口，报告当前 token 可用 / 受限情况。
用法:
    1) 设置环境变量: $env:TUSHARE_TOKEN="你的token"  (PowerShell)
       或直接传参:   python check_privilege.py 你的token
"""
import os
import sys

import tushare as ts


def load_env(path=".env"):
    # 简单读取 .env 文件到环境变量（无需额外依赖）
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            os.environ.setdefault(key.strip(), val.strip())


load_env()

# 读取 token：优先命令行参数，其次环境变量/.env
TOKEN = sys.argv[1] if len(sys.argv) > 1 else os.getenv("TUSHARE_TOKEN", "")
if not TOKEN:
    print("未提供 token。请用 $env:TUSHARE_TOKEN 设置，或作为命令行参数传入。")
    sys.exit(1)

ts.set_token(TOKEN)
pro = ts.pro_api()

# 待探测的接口列表: (接口名, 调用参数, 参考所需积分)
PROBES = [
    ("stock_basic",    dict(exchange="", list_status="L", fields="ts_code,name"), "120"),
    ("trade_cal",      dict(exchange="SSE", start_date="20260101", end_date="20260110"), "120"),
    ("daily",          dict(ts_code="000001.SZ", start_date="20260101", end_date="20260110"), "120"),
    ("weekly",         dict(ts_code="000001.SZ", start_date="20260101", end_date="20260201"), "120"),
    ("daily_basic",    dict(ts_code="000001.SZ", start_date="20260101", end_date="20260110"), "2000"),
    ("adj_factor",     dict(ts_code="000001.SZ", start_date="20260101", end_date="20260110"), "2000"),
    ("index_daily",    dict(ts_code="000300.SH", start_date="20260101", end_date="20260110"), "2000"),
    ("fina_indicator", dict(ts_code="000001.SZ", start_date="20250101", end_date="20260101"), "2000"),
    ("moneyflow",      dict(ts_code="000001.SZ", start_date="20260101", end_date="20260110"), "2000"),
    ("income",         dict(ts_code="000001.SZ", start_date="20250101", end_date="20260101"), "2000"),
    ("stk_factor",     dict(ts_code="000001.SZ", start_date="20260101", end_date="20260110"), "5000"),
    ("stk_mins",       dict(ts_code="000001.SZ", freq="1min"), "5000+"),
]

print(f"{'接口':<16}{'状态':<8}{'参考积分':<10}说明")
print("-" * 70)

ok, rate_limited, denied, other = [], [], [], []
for name, params, need in PROBES:
    try:
        df = pro.query(name, **params)
        rows = len(df)
        print(f"{name:<16}{'可用':<10}{need:<10}返回 {rows} 行")
        ok.append(name)
    except Exception as e:
        msg = str(e).replace("\n", " ")[:60]
        if "频率超限" in msg or "频次" in msg:
            # 频率超限 = 有权限，只是单位时间调用次数受限
            print(f"{name:<16}{'有权限/频次限':<10}{need:<10}{msg}")
            rate_limited.append(name)
        elif "没有接口" in msg or "权限" in msg or "积分" in msg:
            # 真正的权限不足，需要更高积分
            print(f"{name:<16}{'无权限':<10}{need:<10}{msg}")
            denied.append(name)
        else:
            print(f"{name:<16}{'异常':<10}{need:<10}{msg}")
            other.append(name)

print("-" * 70)
print(f"可用 {len(ok)} | 有权限(频次限) {len(rate_limited)} | 无权限 {len(denied)} | 异常 {len(other)}")
if ok or rate_limited:
    print(f"你能用的接口: {', '.join(ok + rate_limited)}")
if denied:
    print(f"需更高积分才能用: {', '.join(denied)}")
