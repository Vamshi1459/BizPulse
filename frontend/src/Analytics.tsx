import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { analyticsExportUrl, getAnalytics } from './api'
import type { AnalyticsReport } from './api'
import './Analytics.css'

const inr = (value: string | number) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(Number(value))
const shortDate = (value: string) => new Date(value + 'T12:00:00Z').toLocaleDateString('en-IN', { day: 'numeric', month: 'short', timeZone: 'Asia/Kolkata' })
const isoToday = () => {
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date())
  const find = (name: string) => parts.find((part) => part.type === name)?.value ?? ''
  return [find('year'), find('month'), find('day')].join('-')
}
function daysBefore(value: string, count: number) {
  const day = new Date(value + 'T00:00:00Z')
  day.setUTCDate(day.getUTCDate() - count)
  return day.toISOString().slice(0, 10)
}

function RevenueChart({ daily }: { daily: AnalyticsReport['daily'] }) {
  const [selected, setSelected] = useState<string | null>(null)
  const max = Math.max(1, ...daily.map((point) => Number(point.revenue)))
  const highlighted = daily.find((point) => point.date === selected)
  const labelEvery = Math.max(1, Math.ceil(daily.length / 8))
  return <article className="card analytics-chart">
    <div className="analytics-panel-heading"><div><h2>Daily sales revenue</h2><p>Completed sales by date · India Standard Time</p></div><span className="chart-legend"><i /> Revenue</span></div>
    <div className="chart-area">
      <div className="chart-y-axis"><span>{inr(max)}</span><span>{inr(max / 2)}</span><span>₹0</span></div>
      <div className="chart-scroll"><div className="bar-plot" style={{ minWidth: Math.max(250, daily.length * 15) }} role="group" aria-label="Daily revenue chart">
        {daily.map((point, index) => <div className="day-column" key={point.date}>
          <button type="button" className={'bar-track' + (selected === point.date ? ' selected-bar' : '')} title={shortDate(point.date) + ': ' + inr(point.revenue) + ', ' + point.orders + ' orders'} aria-label={shortDate(point.date) + ': ' + inr(point.revenue)} onClick={() => setSelected(point.date)}>
            <span className="revenue-bar" style={{ height: Number(point.revenue) / max * 100 + '%' }} />{Number(point.revenue) === 0 && <span className="zero-mark" />}
          </button><span className="day-label">{index % labelEvery === 0 || index === daily.length - 1 ? shortDate(point.date) : ''}</span>
        </div>)}
      </div></div>
    </div>
    <p className="chart-note" role="status">{highlighted ? shortDate(highlighted.date) + ' · ' + inr(highlighted.revenue) + ' · ' + highlighted.orders + ' completed order(s)' : 'Select any bar to see its exact revenue and order count.'}</p>
  </article>
}

export default function Analytics({ demoEnd }: { demoEnd?: string | null }) {
  const today = demoEnd || isoToday()
  const [start, setStart] = useState(() => daysBefore(today, 29))
  const [end, setEnd] = useState(today)
  const [applied, setApplied] = useState(() => ({ start: daysBefore(today, 29), end: today }))
  const [report, setReport] = useState<AnalyticsReport | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    getAnalytics(applied.start, applied.end, controller.signal)
      .then(setReport)
      .catch((err: Error) => { if (!controller.signal.aborted) setError(err.message) })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [applied])

  function loadRange(from: string, to: string) {
    setError(''); setLoading(true); setReport(null); setApplied({ start: from, end: to })
  }
  function preset(days: number) {
    const to = demoEnd || isoToday(); const from = daysBefore(to, days - 1)
    setStart(from); setEnd(to); loadRange(from, to)
  }
  function apply(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (start > end) { setError('Start date must be before or equal to the end date.'); return }
    loadRange(start, end)
  }

  return <section className="analytics-page">
    <div className="inventory-heading"><div><p className="eyebrow">PHASE 05 · BUSINESS INTELLIGENCE</p><h1>Sales analytics</h1><p className="inventory-subtitle">Understand your sales performance, product demand and current stock.</p></div>
      {report && <div className="report-downloads"><a className="button" href={analyticsExportUrl(report.range.start, report.range.end)} download>Download sales CSV</a><a className="secondary-button" href={"/api/analytics/orders-export/?" + new URLSearchParams({ start: report.range.start, end: report.range.end }).toString()} download>All orders CSV</a></div>}
    </div>
    <form className="card report-filters" onSubmit={apply}><div className="period-options"><span>Reporting period</span><button type="button" className="secondary-button" onClick={() => preset(7)}>Last 7 days</button><button type="button" className="secondary-button" onClick={() => preset(30)}>Last 30 days</button></div><div className="date-fields"><label>From<input type="date" required value={start} onChange={(e) => setStart(e.target.value)} /></label><label>Through<input type="date" required value={end} min={start} onChange={(e) => setEnd(e.target.value)} /></label><button type="submit" className="button">Apply</button></div></form>
    {error && <div className="feedback error" role="alert">{error}</div>}
    {loading ? <p className="empty-state" role="status">Calculating your sales report…</p> : report ? <>
      <p className="report-period">{shortDate(report.range.start)} – {shortDate(report.range.end)} · Completed orders only for revenue and profit</p>
      <div className="analytics-kpis">
        <article className="card analytics-kpi"><span>Sales revenue</span><strong>{inr(report.kpis.revenue)}</strong><small>Total completed sales</small></article>
        <article className="card analytics-kpi profit"><span>Gross profit</span><strong>{inr(report.kpis.gross_profit)}</strong><small>{report.kpis.gross_margin_percent === null ? 'No revenue yet' : report.kpis.gross_margin_percent + '% gross margin'}</small></article>
        <article className="card analytics-kpi"><span>Completed orders</span><strong>{report.kpis.completed_orders}</strong><small>{report.kpis.cancelled_orders} cancelled in period</small></article>
        <article className="card analytics-kpi"><span>Average order value</span><strong>{inr(report.kpis.average_order_value)}</strong><small>Revenue ÷ completed orders</small></article>
        <article className="card analytics-kpi"><span>Units sold</span><strong>{report.kpis.units_sold}</strong><small>Quantity of items sold</small></article>
        <article className="card analytics-kpi"><span>Unique customers</span><strong>{report.kpis.unique_customers}</strong><small>Customers with completed sales</small></article>
      </div>
      <RevenueChart daily={report.daily} />
      <div className="analytics-bottom">
        <article className="card top-products"><div className="analytics-panel-heading"><div><h2>Top products</h2><p>Ranked by completed sales revenue</p></div></div>
          {report.top_products.length === 0 ? <p className="empty-state">No completed sales in this date range.</p> : <div className="table-scroll"><table><thead><tr><th>Product</th><th>Units</th><th>Revenue</th></tr></thead><tbody>{report.top_products.map((product) => <tr key={product.product_id + ':' + product.product_sku + ':' + product.product_name}><td><strong>{product.product_name}</strong><small>{product.product_sku}</small></td><td>{product.units}</td><td>{inr(product.revenue)}</td></tr>)}</tbody></table></div>}
        </article>
        <article className="card inventory-snapshot"><div className="analytics-panel-heading"><div><h2>Inventory snapshot</h2><p>Current stock · not date-filtered</p></div></div><div className="snapshot-row"><span>Inventory cost value</span><strong>{inr(report.inventory.cost_value)}</strong></div><div className="snapshot-row"><span>Units available</span><strong>{report.inventory.units}</strong></div><div className="snapshot-row"><span>Low-stock products</span><strong>{report.inventory.low_stock}</strong></div><div className="snapshot-row"><span>Out-of-stock products</span><strong>{report.inventory.out_of_stock}</strong></div><a className="text-button" href="#inventory">Manage inventory →</a></article>
      </div>
      <p className="report-note">Gross profit is sales revenue minus the product cost recorded when each sale was made. It does not include overhead, tax, or other expenses.</p>
    </> : !error && <p className="empty-state">No report available.</p>}
  </section>
}


