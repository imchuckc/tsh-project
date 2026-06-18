"""测试 120 积分下 daily 接口能否一次拉取全市场单日数据"""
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

# 尝试几个最近交易日，拿到第一个有数据的
for d in ["20260617", "20260616", "20260615", "20260612", "20260611"]:
    df = pro.daily(trade_date=d)
    if len(df) > 0:
        print(f"交易日 {d}: 全市场返回 {len(df)} 只股票")
        print(f"字段: {list(df.columns)}")
        print(df.head(3).to_string())
        break
    else:
        print(f"交易日 {d}: 空(可能非交易日)")
