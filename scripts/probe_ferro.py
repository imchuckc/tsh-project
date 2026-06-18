"""探测 ferro-ta API: 确认函数名与调用方式。"""
import numpy as np
import ferro_ta as fta

# 列出关注的指标是否存在
wanted = ["SMA", "EMA", "RSI", "MACD", "ATR", "BBANDS", "STOCH", "OBV", "ADX"]
have = [w for w in wanted if hasattr(fta, w)]
print("可用指标:", have)

# 测试基础调用 (numpy 输入)
close = np.array([10.0, 10.5, 10.2, 10.8, 11.0, 10.7, 11.2, 11.5, 11.3, 11.8] * 3)
high = close + 0.3
low = close - 0.3

print("SMA(5):", np.round(fta.SMA(close, timeperiod=5)[-3:], 3))
print("RSI(14):", np.round(fta.RSI(close, timeperiod=14)[-3:], 2))
macd = fta.MACD(close)
print("MACD 返回类型:", type(macd), "长度:", len(macd) if hasattr(macd, "__len__") else "?")
print("ATR(14):", np.round(fta.ATR(high, low, close, timeperiod=14)[-3:], 3))
