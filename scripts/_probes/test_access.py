"""精确测试: 120积分下 stock_basic / daily_basic / adj_factor 能否各拉一次全市场
这三个接口都支持用 trade_date 一次拉全市场, 复盘每天只需各调1次
"""
import os
import time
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

D = "20260617"  # 已确认的交易日

tests = [
    ("stock_basic", lambda: pro.stock_basic(list_status="L",
        fields="ts_code,symbol,name,area,industry,market,list_date")),
    ("daily_basic", lambda: pro.daily_basic(trade_date=D,
        fields="ts_code,turnover_rate,volume_ratio,pe,pb,total_mv,circ_mv")),
    ("adj_factor",  lambda: pro.adj_factor(trade_date=D)),
]

for name, fn in tests:
    try:
        df = fn()
        print(f"[OK]   {name:<12} 返回 {len(df)} 行 | 字段: {list(df.columns)}")
        print(df.head(3).to_string(), "\n")
    except Exception as e:
        print(f"[FAIL] {name:<12} {str(e)[:80]}\n")
    time.sleep(1)  # 轻微间隔, 避免每分钟频次叠加
