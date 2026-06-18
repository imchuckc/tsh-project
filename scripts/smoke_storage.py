"""冒烟测试: 验证存储层 写分区 -> DuckDB 读回 -> 后复权。"""
from quant.data.client import get_client
from quant.storage import lake

c = get_client()

# 拉两个交易日的全市场日线, 写入分区
for d in ["20260616", "20260617"]:
    if lake.has_partition("daily", d):
        print(f"[skip] daily {d} 已存在")
        continue
    df = c.daily(trade_date=d)
    wrote = lake.write_partition("daily", d, df)
    print(f"[write] daily {d}: {df.height} 行, 写入={wrote}")

# DuckDB 读回 (按代码过滤)
back = lake.read_dataset("daily", ts_code="000001.SZ")
print(f"[read] 000001.SZ 历史: {back.height} 行")
print(back.select(["trade_date", "open", "close", "pct_chg"]))

# 后复权 (adj_factor 缺失时回退未复权)
adj = lake.read_daily_adjusted(ts_code="000001.SZ")
print(f"[adjusted] 列含 adj_close: {'adj_close' in adj.columns}")

# 覆盖情况
print(f"[coverage] {lake.coverage('daily')}")
