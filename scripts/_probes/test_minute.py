"""测试 120 积分下: pro_bar 日线(前复权) 能用吗? 分钟数据能用吗?"""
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

# 测试1: pro_bar 日线前复权 (验证 pro_bar 本身可用)
print("=== 测试1: pro_bar 日线前复权 ===")
try:
    df = ts.pro_bar(ts_code="000001.SZ", adj="qfq",
                    start_date="20260601", end_date="20260617")
    print(f"[OK] 返回 {len(df)} 行, 字段: {list(df.columns)}")
except Exception as e:
    print(f"[FAIL] {str(e)[:100]}")

# 测试2: 分钟数据 (1分钟K线)
print("\n=== 测试2: pro_bar 1分钟K线 ===")
try:
    df = ts.pro_bar(ts_code="000001.SZ", freq="1min",
                    start_date="2026-06-17 09:00:00",
                    end_date="2026-06-17 15:00:00")
    n = len(df) if df is not None else 0
    print(f"[OK] 返回 {n} 行")
    if n:
        print(df.head(3).to_string())
except Exception as e:
    print(f"[FAIL] {str(e)[:120]}")
