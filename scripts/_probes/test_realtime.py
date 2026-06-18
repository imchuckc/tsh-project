"""测试免费实时接口: realtime_quote / realtime_list (抓新浪/东财公开源, 不消耗积分)"""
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

# 测试1: 单股实时报价 (新浪源, 免费)
print("=== realtime_quote (新浪实时报价, 免费) ===")
try:
    df = ts.realtime_quote(ts_code="000001.SZ")
    print(f"[OK] 字段: {list(df.columns)}")
    print(df.to_string())
except Exception as e:
    print(f"[FAIL] {str(e)[:120]}")

# 测试2: 全市场实时列表 (东财源, 免费)
print("\n=== realtime_list (东财实时列表, 免费) ===")
try:
    df = ts.realtime_list(src="dc")
    print(f"[OK] 返回 {len(df)} 行, 字段: {list(df.columns)[:12]}")
    print(df.head(3).to_string())
except Exception as e:
    print(f"[FAIL] {str(e)[:120]}")
