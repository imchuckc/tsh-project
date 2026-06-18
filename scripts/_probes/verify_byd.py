"""交叉验证比亚迪股价: 东财实时源 + 最近日线收盘"""
import os
import tushare as ts


def load_env(path=".env"):
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


load_env()
ts.set_token(os.getenv("TUSHARE_TOKEN"))
pro = ts.pro_api()

CODE = "002594.SZ"

# 数据源1: 东财实时列表 (独立于新浪源)
print("=== 东财实时源 ===")
try:
    df = ts.realtime_list(src="dc")
    row = df[df["TS_CODE"] == CODE]
    if len(row):
        r = row.iloc[0]
        print(f"{r['NAME']}  现价 {r['PRICE']}  涨跌 {r['PCT_CHANGE']}%  换手 {r.get('TURNOVER_RATE','-')}%")
except Exception as e:
    print(f"[FAIL] {str(e)[:80]}")

# 数据源2: 官方日线最近5个交易日收盘 (确认连续性)
print("\n=== 最近日线收盘 (daily接口) ===")
try:
    df = pro.daily(ts_code=CODE, start_date="20260610", end_date="20260618")
    print(df[["trade_date", "open", "high", "low", "close", "pct_chg"]].to_string(index=False))
except Exception as e:
    print(f"[FAIL] {str(e)[:80]}")
