import { useEffect, useMemo, useState } from 'react'
import { Activity, ArrowDownRight, ArrowUpRight, RefreshCw, Wallet, TrendingUp, ShieldCheck } from 'lucide-react'
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'

const money = n => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 }).format(Number(n || 0))
const demoSymbols = ['RELIANCE.NS','TCS.NS','INFY.NS','HDFCBANK.NS','ICICIBANK.NS']

export default function App() {
  const [stocks, setStocks] = useState([])
  const [account, setAccount] = useState(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [lastUpdated, setLastUpdated] = useState('')
  const [tab, setTab] = useState('overview')

  async function loadAll() {
    setBusy(true); setMessage('')
    try {
      const [s, a] = await Promise.all([fetch('/api/scan/'), fetch('/api/account/')])
      if (!s.ok || !a.ok) throw new Error('Backend API did not respond. Start Django on port 8000.')
      const sd = await s.json(), ad = await a.json()
      setStocks(sd.results || []); setAccount(ad)
      setLastUpdated(new Date().toLocaleString('en-IN'))
    } catch (e) { setMessage(e.message) }
    finally { setBusy(false) }
  }

  async function runPaper() {
    setBusy(true); setMessage('')
    try {
      const response = await fetch('/api/paper/run/', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ symbols: demoSymbols })
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.error || 'Paper trading request failed')
      setMessage(data.actions.map(x => `${x.symbol}: ${x.action}${x.pnl !== undefined ? ` (${money(x.pnl)})` : ''}`).join(' • '))
      await loadAll()
    } catch (e) { setMessage(e.message); setBusy(false) }
  }

  useEffect(() => { loadAll() }, [])
  const available = stocks.filter(x => x.available)
  const buys = available.filter(x => x.signal === 'BUY').length
  const sells = available.filter(x => x.signal === 'SELL').length
  const chartData = useMemo(() => available.map(x => ({ name: x.symbol.replace('.NS',''), price: x.price || 0 })), [available])
  const equity = account ? Number(account.cash) + Number(account.invested) : 100000

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-icon"><Activity size={21}/></div><div><b>NSE Algo Trader</b><small>SWING TRADING TERMINAL</small></div></div>
      <div className="nav-label">WORKSPACE</div>
      {['overview','market scanner','paper portfolio','trade history'].map((item, i) =>
        <button key={item} className={`nav-item ${tab === item ? 'active' : ''}`} onClick={() => setTab(item)}>
          {['▦','⌕','◫','↗'][i]} <span>{item}</span>
        </button>)}
      <div className="sidebar-bottom"><ShieldCheck size={17}/><span>Paper mode only<br/><small>No broker connected</small></span></div>
    </aside>
    <main className="main">
      <header className="topbar"><div><span className="eyebrow">INDIA · NSE</span><h1>{tab === 'overview' ? 'Market overview' : tab.replace(/\b\w/g, c => c.toUpperCase())}</h1></div>
        <div className="top-actions"><span className="live-pill"><i/> PAPER TRADING</span><button className="icon-btn" onClick={loadAll} disabled={busy}><RefreshCw size={17}/></button></div>
      </header>
      <div className="notice"><ShieldCheck size={17}/><span><b>Simulation only.</b> Signals are educational examples, not investment advice. No real orders are placed.</span></div>
      {message && <div className="message">{message}</div>}
      {tab === 'overview' && <>
        <section className="stats-grid">
          <Stat title="Virtual account equity" value={money(equity)} icon={<Wallet/>} sub="Starting balance ₹1,00,000"/>
          <Stat title="Available cash" value={money(account?.cash ?? 100000)} icon={<Activity/>} sub="After virtual positions"/>
          <Stat title="BUY signals" value={buys} icon={<ArrowUpRight/>} sub={`${available.length} symbols analysed`} green/>
          <Stat title="SELL signals" value={sells} icon={<ArrowDownRight/>} sub="Rule-based alerts" red/>
        </section>
        <section className="content-grid">
          <div className="panel chart-panel"><div className="panel-head"><div><h2>Watchlist price snapshot</h2><p>Latest available daily close · ₹</p></div><button className="text-btn" onClick={loadAll}>Refresh data</button></div>
            <div className="chart-wrap">{chartData.length ? <ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData}><defs><linearGradient id="fillPrice" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#38bdf8" stopOpacity={0.3}/><stop offset="100%" stopColor="#38bdf8" stopOpacity={0}/></linearGradient></defs><XAxis dataKey="name" stroke="#75839a" tickLine={false}/><YAxis stroke="#75839a" tickLine={false} domain={['auto','auto']}/><Tooltip contentStyle={{background:'#111c2e',border:'1px solid #26354b',borderRadius:10}}/><Area type="monotone" dataKey="price" stroke="#38bdf8" fill="url(#fillPrice)" strokeWidth={2}/></AreaChart></ResponsiveContainer> : <div className="empty">Load market data to see the price snapshot.</div>}</div>
          </div>
          <div className="panel signal-panel"><div className="panel-head"><div><h2>Signal summary</h2><p>Current scanner results</p></div><Activity size={18}/></div>
            <div className="signal-row"><span>BUY opportunities</span><b className="green-text">{buys}</b></div><div className="signal-row"><span>SELL alerts</span><b className="red-text">{sells}</b></div><div className="signal-row"><span>HOLD / unavailable</span><b>{stocks.length - buys - sells}</b></div>
            <button className="primary-btn full" onClick={runPaper} disabled={busy}>{busy ? 'Working…' : 'Run paper trading scan'}</button>
            <p className="hint">Runs the scanner and may open/close virtual positions according to the example rules.</p>
          </div>
        </section>
        <StockTable stocks={stocks}/>
      </>}
      {tab === 'market scanner' && <StockTable stocks={stocks}/>}
      {tab === 'paper portfolio' && <section className="panel"><div className="panel-head"><div><h2>Open virtual positions</h2><p>Positions saved in the database</p></div></div><div className="table-scroll"><table><thead><tr><th>SYMBOL</th><th>QTY</th><th>ENTRY</th><th>STOP</th><th>TARGET</th></tr></thead><tbody>{account?.positions?.length ? account.positions.map(p=><tr key={p.symbol}><td>{p.symbol}</td><td>{p.quantity}</td><td>{money(p.entry_price)}</td><td>{money(p.stop_price)}</td><td>{money(p.target_price)}</td></tr>) : <tr><td colSpan="5" className="empty-cell">No open positions yet. Run paper trading scan.</td></tr>}</tbody></table></div></section>}
      {tab === 'trade history' && <section className="panel"><div className="panel-head"><div><h2>Closed paper trades</h2><p>Realised profit and loss</p></div></div><div className="table-scroll"><table><thead><tr><th>SYMBOL</th><th>QTY</th><th>ENTRY</th><th>EXIT</th><th>P&amp;L</th><th>REASON</th></tr></thead><tbody>{account?.trades?.length ? account.trades.map(t=><tr key={t.id}><td>{t.symbol}</td><td>{t.quantity}</td><td>{money(t.entry_price)}</td><td>{money(t.exit_price)}</td><td className={t.pnl >= 0 ? 'green-text':'red-text'}>{money(t.pnl)}</td><td>{t.reason}</td></tr>) : <tr><td colSpan="6" className="empty-cell">No closed trades yet.</td></tr>}</tbody></table></div></section>}
      <footer>Data provider: Yahoo Finance via yfinance · Last refreshed: {lastUpdated || 'Not yet loaded'} · For education only.</footer>
    </main>
  </div>
}

function Stat({title,value,icon,sub,green,red}) {
  return <div className="stat-card"><div className="stat-top"><span>{title}</span><i>{icon}</i></div><strong className={green?'green-text':red?'red-text':''}>{value}</strong><small>{sub}</small></div>
}
function StockTable({stocks}) {
  return <section className="panel table-panel"><div className="panel-head"><div><h2>NSE watchlist scanner</h2><p>Daily timeframe · RSI(14), MACD(12,26,9), trend and breakout rules</p></div><span className="count">{stocks.length} symbols</span></div>
    <div className="table-scroll"><table><thead><tr><th>STOCK</th><th>PRICE</th><th>CHANGE</th><th>RSI</th><th>MACD</th><th>SUPPORT</th><th>RESISTANCE</th><th>TREND</th><th>SIGNAL</th></tr></thead>
      <tbody>{stocks.map(s=><tr key={s.symbol}><td className="symbol">{s.symbol?.replace('.NS','')}</td>{s.available ? <>
        <td>{money(s.price)}</td><td className={s.change_pct>=0?'green-text':'red-text'}>{s.change_pct}%</td><td>{s.rsi}</td><td>{s.macd}</td><td>{money(s.support)}</td><td>{money(s.resistance)}</td><td>{s.hh&&s.hl?'HH + HL':'—'}</td><td><span className={`badge ${s.signal.toLowerCase()}`}>{s.signal}</span></td>
      </> : <td colSpan="8" className="muted">{s.error || 'Data unavailable'}</td>}</tr>)}
      {!stocks.length && <tr><td colSpan="9" className="empty-cell">Waiting for market data. Check that Django is running and internet access is available.</td></tr>}</tbody>
    </table></div>
  </section>
}
