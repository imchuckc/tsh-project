"""冒烟测试: 验证数据客户端 daily / realtime 可用。"""
from quant.data.client import RealtimeError, get_client

c = get_client()

# 1. daily 全市场单日 (50次/分, 安全)
df = c.daily(trade_date="20260617")
print(f"[daily] {df.height} 行, 列: {df.columns[:6]}...")

# 2. 免费实时单股盘口 (新浪源, 较稳)
try:
    q = c.realtime_quote("000001.SZ")
    print(f"[realtime_quote] {q.height} 行, 现价列存在: {'PRICE' in q.columns}")
except RealtimeError as e:
    print(f"[realtime_quote] 源不稳定: {e}")

# 3. 免费实时全市场 (东财源, 不稳定, 已带重试)
try:
    rt = c.realtime_list()
    print(f"[realtime_list] {rt.height} 行, 列前8: {rt.columns[:8]}")
except RealtimeError as e:
    print(f"[realtime_list] 源不稳定(可稍后重试): {e}")
