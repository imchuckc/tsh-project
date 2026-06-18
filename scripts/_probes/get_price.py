"""查询单只股票实时价格 (免费 realtime_quote, 新浪源)
用法: python get_price.py 002594.SZ
"""
import os
import sys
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

code = sys.argv[1] if len(sys.argv) > 1 else "002594.SZ"
df = ts.realtime_quote(ts_code=code)
r = df.iloc[0]

# 计算涨跌幅
pct = (float(r["PRICE"]) - float(r["PRE_CLOSE"])) / float(r["PRE_CLOSE"]) * 100

print(f"{r['NAME']} ({r['TS_CODE']})  {r['DATE']} {r['TIME']}")
print(f"现价: {r['PRICE']}   涨跌: {pct:+.2f}%")
print(f"今开: {r['OPEN']}  昨收: {r['PRE_CLOSE']}  最高: {r['HIGH']}  最低: {r['LOW']}")
print(f"成交量: {float(r['VOLUME'])/100:.0f} 手   成交额: {float(r['AMOUNT'])/1e8:.2f} 亿")
print(f"买一: {r['B1_P']} ({r['B1_V']})   卖一: {r['A1_P']} ({r['A1_V']})")
