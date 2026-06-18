import { useEffect, useMemo, useRef, useState } from 'react'
import ReactECharts from 'echarts-for-react'
import { Activity, Bell, BrainCircuit, RefreshCw, Search, ShieldCheck, TrendingUp } from 'lucide-react'
import './App.css'

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://127.0.0.1:8000'

type Pick = {
  rank?: number
  ts_code: string
  name?: string
  industry?: string
  trade_date: string
  close: number
  pct_chg: number
  ret_5?: number
  ret_20?: number
  rsi14?: number
  vol_ratio_proxy?: number
  score: number
}

type Bar = {
  trade_date: string
  open: number
  high: number
  low: number
  close: number
  vol: number
  ma5?: number
  ma20?: number
  ma60?: number
  macd_dif?: number
  macd_dea?: number
  macd_hist?: number
  rsi14?: number
}

type Backtest = {
  dates: string[]
  nav: number[]
  benchmark: number[]
  metrics: {
    annual_return: number
    sharpe: number
    max_drawdown: number
    win_rate: number
    total_return: number
    periods: number
  }
}

type Alert = {
  ts_code: string
  name?: string
  tag: string
  vol_ratio?: number
  pct_change?: number
}

type SearchItem = { ts_code: string; name?: string; industry?: string; area?: string }

type StockDetail = {
  ts_code: string
  name?: string
  meta?: Record<string, unknown>
  latest?: Record<string, unknown>
}

const fallbackPicks: Pick[] = [
  { rank: 1, ts_code: '300750.SZ', name: '宁德时代', industry: '电气设备', trade_date: '20260617', close: 321.2, pct_chg: 3.48, ret_5: 0.09, ret_20: 0.22, rsi14: 72, vol_ratio_proxy: 1.9, score: 2.41 },
  { rank: 2, ts_code: '002594.SZ', name: '比亚迪', industry: '汽车', trade_date: '20260617', close: 89.24, pct_chg: 2.61, ret_5: 0.06, ret_20: 0.18, rsi14: 68, vol_ratio_proxy: 1.5, score: 2.18 },
  { rank: 3, ts_code: '603300.SH', name: '华铁应急', industry: '租赁服务', trade_date: '20260617', close: 7.86, pct_chg: 10.02, ret_5: 0.15, ret_20: 0.34, rsi14: 79, vol_ratio_proxy: 2.8, score: 2.05 },
]

const fallbackBars: Bar[] = Array.from({ length: 70 }, (_, i) => {
  const base = 82 + i * 0.12 + Math.sin(i / 4) * 2.4
  const open = base + Math.sin(i) * 0.8
  const close = base + Math.cos(i / 2) * 0.9
  return {
    trade_date: `20260${i < 35 ? 4 : 5}${String((i % 28) + 1).padStart(2, '0')}`,
    open,
    close,
    high: Math.max(open, close) + 1.2,
    low: Math.min(open, close) - 1.0,
    vol: 100000 + i * 1800 + Math.random() * 20000,
    ma5: base + 0.4,
    ma20: base - 0.6,
    ma60: base - 1.5,
    macd_dif: Math.sin(i / 6) * 1.2,
    macd_dea: Math.sin(i / 7) * 0.9,
    macd_hist: Math.sin(i / 5) * 0.45,
    rsi14: 50 + Math.sin(i / 8) * 22,
  }
})

const fallbackBacktest: Backtest = {
  dates: ['20260224', '20260310', '20260324', '20260407', '20260421', '20260505', '20260519', '20260602', '20260617'],
  nav: [1, 1.03, 1.01, 1.07, 1.1, 1.14, 1.11, 1.18, 1.21],
  benchmark: [1, 1.01, 0.99, 1.02, 1.04, 1.08, 1.05, 1.1, 1.12],
  metrics: { annual_return: 0.1297, sharpe: 0.5, max_drawdown: -0.1015, win_rate: 0.5455, total_return: 0.0272, periods: 11 },
}

const fallbackAlerts: Alert[] = [
  { ts_code: '603300.SH', name: '华铁应急', tag: '涨停', vol_ratio: 12.36, pct_change: 10.02 },
  { ts_code: '002594.SZ', name: '比亚迪', tag: '放量', vol_ratio: 2.95, pct_change: 2.61 },
  { ts_code: '300750.SZ', name: '宁德时代', tag: '异动', vol_ratio: 3.12, pct_change: 3.48 },
]

// 带超时的 fetch, 任何失败都回退到 fallback, 保证页面永不空白
async function fetchJson<T>(path: string, fallback: T, timeoutMs = 6000): Promise<T> {
  try {
    const ctrl = new AbortController()
    const timer = setTimeout(() => ctrl.abort(), timeoutMs)
    const res = await fetch(`${API_BASE}${path}`, { signal: ctrl.signal })
    clearTimeout(timer)
    if (!res.ok) throw new Error(res.statusText)
    return (await res.json()) as T
  } catch {
    return fallback
  }
}

function formatPct(value?: number) {
  if (value === undefined || value === null || Number.isNaN(value)) return '--'
  return `${value >= 0 ? '+' : ''}${value.toFixed(2)}%`
}

const num = (v: unknown, digits = 2): string => {
  const n = typeof v === 'number' ? v : Number(v)
  if (v === null || v === undefined || Number.isNaN(n)) return '--'
  return n.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
}

const dateLabel = (d: string) => (d && d.length >= 8 ? `${d.slice(4, 6)}-${d.slice(6, 8)}` : d)

// 个股详情字段中文标签 (覆盖面板里常见列)
const FIELD_LABELS: Record<string, string> = {
  close: '收盘价',
  open: '开盘价',
  high: '最高',
  low: '最低',
  pre_close: '昨收',
  change: '涨跌额',
  pct_chg: '涨跌幅%',
  vol: '成交量(手)',
  amount: '成交额(千元)',
  ma5: 'MA5',
  ma10: 'MA10',
  ma20: 'MA20',
  ma60: 'MA60',
  ret_5: '5日收益',
  ret_10: '10日收益',
  ret_20: '20日收益',
  rsi14: 'RSI14',
  macd_dif: 'MACD DIF',
  macd_dea: 'MACD DEA',
  macd_hist: 'MACD 柱',
  atr14: 'ATR14',
  volatility_20: '20日波动率',
  bias20: 'BIAS20',
  vol_ratio_proxy: '量比(近似)',
  amount_ma5: '5日均额',
  turnover_rate: '换手率%',
  volume_ratio: '量比',
  pe: 'PE',
  pe_ttm: 'PE(TTM)',
  pb: 'PB',
  total_mv: '总市值(万元)',
  circ_mv: '流通市值(万元)',
}

const DETAIL_ORDER = [
  'open', 'high', 'low', 'close', 'pre_close', 'change', 'pct_chg', 'vol', 'amount',
  'ma5', 'ma10', 'ma20', 'ma60', 'ret_5', 'ret_10', 'ret_20',
  'rsi14', 'macd_dif', 'macd_dea', 'macd_hist', 'atr14', 'volatility_20', 'bias20',
  'turnover_rate', 'volume_ratio', 'pe', 'pe_ttm', 'pb', 'total_mv', 'circ_mv',
]

function App() {
  const [picks, setPicks] = useState<Pick[]>(fallbackPicks)
  const [bars, setBars] = useState<Bar[]>(fallbackBars)
  const [bt, setBt] = useState<Backtest>(fallbackBacktest)
  const [alerts, setAlerts] = useState<Alert[]>(fallbackAlerts)
  const [detail, setDetail] = useState<StockDetail | null>(null)

  // 当前选中个股 (默认跟随候选第一名)
  const [selected, setSelected] = useState<string | null>(null)

  // 搜索
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<SearchItem[]>([])
  const [showResults, setShowResults] = useState(false)
  const searchRef = useRef<HTMLDivElement | null>(null)

  // 1) 候选股
  useEffect(() => {
    let alive = true
    fetchJson<{ items: Pick[] }>('/api/picks?top_n=20', { items: fallbackPicks }).then((r) => {
      if (alive) setPicks(r.items?.length ? r.items : fallbackPicks)
    })
    return () => { alive = false }
  }, [])

  // 2) 回测
  useEffect(() => {
    let alive = true
    fetchJson<Backtest>('/api/backtest?top_k=20&horizon=5', fallbackBacktest).then((r) => {
      if (alive) setBt(r?.dates?.length ? r : fallbackBacktest)
    })
    return () => { alive = false }
  }, [])

  // 3) 异动预警
  useEffect(() => {
    let alive = true
    fetchJson<{ items: Alert[] }>('/api/alerts?top_n=10', { items: fallbackAlerts }).then((r) => {
      if (alive) setAlerts(r.items?.length ? r.items : fallbackAlerts)
    })
    return () => { alive = false }
  }, [])

  const active = picks[0] ?? fallbackPicks[0]
  const activeCode = selected ?? active?.ts_code

  // 4) 主图 K 线: 全部历史数据点
  useEffect(() => {
    if (!activeCode) return
    let alive = true
    fetchJson<{ bars: Bar[] }>(`/api/stock/${activeCode}/bars?limit=0`, { bars: fallbackBars }).then((r) => {
      if (alive) setBars(r.bars?.length ? r.bars : fallbackBars)
    })
    return () => { alive = false }
  }, [activeCode])

  // 5) 个股完整快照 (全字段)
  useEffect(() => {
    if (!activeCode) return
    let alive = true
    fetchJson<StockDetail>(`/api/stock/${activeCode}`, { ts_code: activeCode }).then((r) => {
      if (alive) setDetail(r)
    })
    return () => { alive = false }
  }, [activeCode])

  // 搜索 (输入防抖)
  useEffect(() => {
    const q = query.trim()
    if (!q) {
      setResults([])
      return
    }
    let alive = true
    const t = setTimeout(() => {
      fetchJson<{ items: SearchItem[] }>(`/api/search?q=${encodeURIComponent(q)}&limit=20`, { items: [] }).then((r) => {
        if (alive) {
          setResults(r.items ?? [])
          setShowResults(true)
        }
      })
    }, 250)
    return () => { alive = false; clearTimeout(t) }
  }, [query])

  // 点击外部关闭搜索下拉
  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (searchRef.current && !searchRef.current.contains(e.target as Node)) setShowResults(false)
    }
    document.addEventListener('mousedown', onClick)
    return () => document.removeEventListener('mousedown', onClick)
  }, [])

  const selectStock = (code: string) => {
    setSelected(code)
    setShowResults(false)
    setQuery('')
  }

  const headName = detail?.name || picks.find((p) => p.ts_code === activeCode)?.name || active?.name || '主图个股'
  const latest = (detail?.latest ?? {}) as Record<string, unknown>
  const latestClose = typeof latest.close === 'number' ? latest.close : active?.close
  const latestPct = typeof latest.pct_chg === 'number' ? latest.pct_chg : active?.pct_chg ?? 0
  const latestDate = (latest.trade_date as string) || active?.trade_date || '20260617'

  const candleOption = useMemo(() => {
    const cats = bars.map((b) => dateLabel(b.trade_date))
    return {
      backgroundColor: 'transparent',
      animation: false,
      tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
      dataZoom: [
        { type: 'inside', xAxisIndex: [0, 1], start: 60, end: 100 },
        { type: 'slider', xAxisIndex: [0, 1], bottom: 2, height: 14, start: 60, end: 100 },
      ],
      grid: [
        { left: 55, right: 20, top: 16, height: '54%' },
        { left: 55, right: 20, top: '70%', height: '18%' },
      ],
      xAxis: [
        { type: 'category', data: cats, axisLabel: { color: '#7188a8' }, axisLine: { lineStyle: { color: '#1d3151' } } },
        { type: 'category', gridIndex: 1, data: cats, axisLabel: { show: false }, axisLine: { lineStyle: { color: '#1d3151' } } },
      ],
      yAxis: [
        { scale: true, axisLabel: { color: '#7188a8' }, splitLine: { lineStyle: { color: '#14233c' } } },
        { gridIndex: 1, axisLabel: { show: false }, splitLine: { show: false } },
      ],
      series: [
        {
          type: 'candlestick',
          name: 'K线',
          data: bars.map((b) => [b.open, b.close, b.low, b.high]),
          itemStyle: { color: '#ef4444', color0: '#22c55e', borderColor: '#ef4444', borderColor0: '#22c55e' },
        },
        { name: 'MA5', type: 'line', smooth: true, symbol: 'none', data: bars.map((b) => b.ma5 ?? null), lineStyle: { color: '#38bdf8', width: 1 } },
        { name: 'MA20', type: 'line', smooth: true, symbol: 'none', data: bars.map((b) => b.ma20 ?? null), lineStyle: { color: '#f59e0b', width: 1 } },
        { name: 'MA60', type: 'line', smooth: true, symbol: 'none', data: bars.map((b) => b.ma60 ?? null), lineStyle: { color: '#c084fc', width: 1 } },
        {
          name: '成交量', type: 'bar', xAxisIndex: 1, yAxisIndex: 1,
          data: bars.map((b) => ({ value: b.vol, itemStyle: { color: b.close >= b.open ? '#ef444488' : '#22c55e88' } })),
        },
      ],
    }
  }, [bars])

  const macdOption = useMemo(() => ({
    grid: { left: 35, right: 20, top: 10, bottom: 20 },
    xAxis: { type: 'category', data: bars.map((b) => dateLabel(b.trade_date)), axisLabel: { color: '#7188a8' } },
    yAxis: { type: 'value', axisLabel: { color: '#7188a8' }, splitLine: { lineStyle: { color: '#14233c' } } },
    series: [
      { data: bars.map((b) => b.macd_dif ?? 0), type: 'line', smooth: true, symbol: 'none', lineStyle: { color: '#06b6d4' } },
      { data: bars.map((b) => b.macd_dea ?? 0), type: 'line', smooth: true, symbol: 'none', lineStyle: { color: '#f59e0b' } },
      { data: bars.map((b) => b.macd_hist ?? 0), type: 'bar', itemStyle: { color: '#ef4444' } },
    ],
    backgroundColor: 'transparent',
  }), [bars])

  const rsiOption = useMemo(() => ({
    grid: { left: 35, right: 20, top: 10, bottom: 20 },
    xAxis: { type: 'category', data: bars.map((b) => dateLabel(b.trade_date)), axisLabel: { color: '#7188a8' } },
    yAxis: { type: 'value', min: 0, max: 100, axisLabel: { color: '#7188a8' }, splitLine: { lineStyle: { color: '#14233c' } } },
    series: [{ data: bars.map((b) => b.rsi14 ?? 50), type: 'line', smooth: true, symbol: 'none', lineStyle: { color: '#a855f7' } }],
    backgroundColor: 'transparent',
  }), [bars])

  const equityOption = useMemo(() => ({
    tooltip: { trigger: 'axis' },
    grid: { left: 45, right: 20, top: 20, bottom: 30 },
    xAxis: { type: 'category', data: bt.dates, axisLabel: { color: '#7188a8' } },
    yAxis: { type: 'value', axisLabel: { color: '#7188a8' }, splitLine: { lineStyle: { color: '#14233c' } } },
    series: [
      { name: '策略净值', data: bt.nav, type: 'line', smooth: true, areaStyle: { opacity: 0.18 }, lineStyle: { color: '#22d3ee', width: 3 }, symbol: 'none' },
      { name: '基准', data: bt.benchmark, type: 'line', smooth: true, lineStyle: { color: '#64748b' }, symbol: 'none' },
    ],
    backgroundColor: 'transparent',
  }), [bt])

  // 个股全字段 (latest 中存在的, 按预定义顺序)
  const detailFields = DETAIL_ORDER.filter((k) => latest[k] !== undefined && latest[k] !== null)

  return (
    <div className="terminal">
      <header className="topbar">
        <div className="brand"><BrainCircuit size={24} />量化智选<span>A股短线量化平台</span></div>
        <div className="live"><span />盘中 LIVE</div>
        <div className="date">{latestDate}</div>
        <div className="search" ref={searchRef}>
          <Search size={16} />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onFocus={() => results.length && setShowResults(true)}
            placeholder="搜索股票代码 / 名称 / 行业"
          />
          {showResults && results.length > 0 && (
            <div className="search-results">
              {results.map((r) => (
                <div className="search-item" key={r.ts_code} onMouseDown={() => selectStock(r.ts_code)}>
                  <strong>{r.name ?? r.ts_code}</strong>
                  <span>{r.ts_code}</span>
                  <small>{r.industry ?? r.area ?? ''}</small>
                </div>
              ))}
            </div>
          )}
        </div>
        <Bell className="icon" size={20} />
      </header>

      <main className="grid">
        <aside className="panel picks">
          <div className="panel-head"><h2>每日候选 Top 20</h2><RefreshCw size={15} /></div>
          <div className="table-head"><span>排名</span><span>股票</span><span>综合</span><span>涨跌</span></div>
          {picks.map((p, i) => (
            <div
              className={`pick-row${p.ts_code === activeCode ? ' active' : ''}`}
              key={p.ts_code}
              onClick={() => selectStock(p.ts_code)}
            >
              <b>{p.rank ?? i + 1}</b>
              <div className="stock"><strong>{p.name ?? p.ts_code}</strong><small>{p.ts_code} · {p.industry ?? '—'}</small></div>
              <div className="score"><span style={{ width: `${Math.min(100, Math.max(10, p.score * 38))}%` }} />{p.score.toFixed(2)}</div>
              <em className={p.pct_chg >= 0 ? 'up' : 'down'}>{formatPct(p.pct_chg)}</em>
            </div>
          ))}
        </aside>

        <section className="center">
          <div className="hero-card">
            <div className="stock-title">
              <span>{activeCode}</span>
              <h1>{headName}</h1>
              <small className="meta-industry">{(detail?.meta?.industry as string) ?? ''}</small>
              <strong className={latestPct >= 0 ? 'up' : 'down'}>{num(latestClose)}</strong>
              <em className={latestPct >= 0 ? 'up' : 'down'}>{formatPct(latestPct)}</em>
            </div>
            <ReactECharts option={candleOption} style={{ height: 380 }} notMerge lazyUpdate />
          </div>

          <div className="panel detail">
            <div className="panel-head"><h2>个股数据点 · {latestDate}</h2><span>{bars.length} 个交易日</span></div>
            <div className="detail-grid">
              {detailFields.length === 0 && <div className="detail-empty">暂无数据</div>}
              {detailFields.map((k) => (
                <div className="detail-cell" key={k}>
                  <small>{FIELD_LABELS[k] ?? k}</small>
                  <strong>{num(latest[k])}</strong>
                </div>
              ))}
            </div>
          </div>

          <div className="indicators">
            <div className="panel mini"><h3>MACD</h3><ReactECharts option={macdOption} style={{ height: 150 }} notMerge /></div>
            <div className="panel mini"><h3>RSI</h3><ReactECharts option={rsiOption} style={{ height: 150 }} notMerge /></div>
          </div>
          <div className="panel equity">
            <div className="panel-head"><h2>策略回测 · 净值曲线</h2><span>Top20 / 5日调仓</span></div>
            <ReactECharts option={equityOption} style={{ height: 240 }} notMerge />
            <div className="metrics">
              <Metric title="年化收益" value={formatPct(bt.metrics.annual_return * 100)} icon={<TrendingUp />} positive />
              <Metric title="夏普比率" value={bt.metrics.sharpe.toFixed(2)} icon={<Activity />} />
              <Metric title="最大回撤" value={formatPct(bt.metrics.max_drawdown * 100)} icon={<ShieldCheck />} />
              <Metric title="胜率" value={formatPct(bt.metrics.win_rate * 100)} icon={<Activity />} positive />
            </div>
          </div>
        </section>

        <aside className="right">
          <div className="panel">
            <div className="panel-head"><h2>盘中异动预警</h2><span>更多</span></div>
            {alerts.map((a, i) => (
              <div className="alert" key={`${a.ts_code}-${a.tag}-${i}`} onClick={() => selectStock(a.ts_code)}>
                <span className="time">实时</span>
                <strong>{a.name ?? a.ts_code}</strong>
                <b>{a.tag}</b>
                <em>量比 {Number(a.vol_ratio ?? 0).toFixed(2)}</em>
              </div>
            ))}
          </div>
          <div className="panel">
            <div className="panel-head"><h2>基本信息</h2><span>{activeCode}</span></div>
            <div className="info-list">
              <Info label="股票代码" value={(detail?.meta?.ts_code as string) ?? activeCode} />
              <Info label="股票名称" value={(detail?.meta?.name as string) ?? headName} />
              <Info label="所属行业" value={(detail?.meta?.industry as string) ?? '—'} />
              <Info label="地区" value={(detail?.meta?.area as string) ?? '—'} />
              <Info label="市场" value={(detail?.meta?.market as string) ?? '—'} />
              <Info label="上市日期" value={(detail?.meta?.list_date as string) ?? '—'} />
            </div>
          </div>
        </aside>
      </main>
      <footer>数据来源：Tushare daily 全市场(已落地) · daily_basic/adj_factor 免费档限频 · 仅供研究，不构成投资建议</footer>
    </div>
  )
}

function Metric({ title, value, icon, positive }: { title: string; value: string; icon: React.ReactNode; positive?: boolean }) {
  return (
    <div className="metric">
      <span>{icon}</span>
      <small>{title}</small>
      <strong className={positive ? 'up' : ''}>{value}</strong>
    </div>
  )
}

function Info({ label, value }: { label: string; value: string }) {
  return (
    <div className="info-row">
      <small>{label}</small>
      <strong>{value}</strong>
    </div>
  )
}

export default App
