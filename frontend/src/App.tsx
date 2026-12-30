import { useEffect, useState } from 'react'
import { getOrders, getProducts, getSession, logout } from './api'
import type { SessionUser } from './api'
import Analytics from './Analytics'
import Customers from './Customers'
import Login from './Login'
import Orders from './Orders'
import Products from './Products'
import Team from './Team'
import './App.css'
import './Auth.css'

type Connection = 'checking' | 'online' | 'offline'
type Page = 'overview' | 'inventory' | 'customers' | 'orders' | 'team' | 'analytics'

const currency = (value: number) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(value)
function getPage(): Page {
  const hash = window.location.hash
  if (hash === '#inventory') return 'inventory'
  if (hash === '#customers') return 'customers'
  if (hash === '#orders') return 'orders'
  if (hash === '#team') return 'team'
  if (hash === '#analytics') return 'analytics'
  return 'overview'
}

const modules = [
  { name: 'Products & inventory', label: 'LIVE', detail: 'Manage SKUs, stock levels and reorder alerts.' },
  { name: 'Customers & orders', label: 'LIVE', detail: 'Manage customers and record sales with stock updates.' },
  { name: 'Sales analytics', label: 'LIVE', detail: 'Track revenue, sales trends and export reports.' },
  { name: 'Team access', label: 'LIVE', detail: 'Secure sign-in and owner/staff permissions.' },
]

const navigation: { page: Page; title: string }[] = [
  { page: 'overview', title: 'Overview' },
  { page: 'inventory', title: 'Products & inventory' },
  { page: 'customers', title: 'Customers' },
  { page: 'orders', title: 'Orders' },
  { page: 'analytics', title: 'Sales analytics' },
  { page: 'team', title: 'Team access' },
]

function App() {
  const [connection, setConnection] = useState<Connection>('checking')
  const [attempt, setAttempt] = useState(0)
  const [user, setUser] = useState<SessionUser | null>(null)
  const [sessionReady, setSessionReady] = useState(false)
  const [sessionError, setSessionError] = useState('')
  const [page, setPage] = useState<Page>(getPage)
  const [summary, setSummary] = useState<{ inStock: number; alerts: number; revenue: number; orders: number } | null>(null)

  const isOwner = user?.role === 'owner'
  const isDemo = user?.role === 'demo'
  const canSeeAnalytics = isOwner || isDemo
  const activePage = ((page === 'team' && !isOwner) || (page === 'analytics' && !canSeeAnalytics)) ? 'overview' : page

  useEffect(() => {
    const controller = new AbortController()
    getSession(controller.signal)
      .then((response) => { setUser(response.user); setSessionReady(true) })
      .catch((err: Error) => { if (!controller.signal.aborted) { setSessionError(err.message); setSessionReady(true) } })
    return () => controller.abort()
  }, [])

  useEffect(() => {
    const navigate = () => setPage(getPage())
    window.addEventListener('hashchange', navigate)
    return () => window.removeEventListener('hashchange', navigate)
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/health/', { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error('Backend unavailable')
        const data: { status?: string } = await response.json()
        if (data.status !== 'ok') throw new Error('Unexpected response')
        setConnection('online')
      })
      .catch(() => { if (!controller.signal.aborted) setConnection('offline') })
    return () => controller.abort()
  }, [attempt])

  useEffect(() => {
    if (!user || activePage !== 'overview' || connection !== 'online') return
    const controller = new AbortController()
    Promise.all([getProducts('', '', controller.signal), getOrders(controller.signal)])
      .then(([products, orders]) => {
        const completed = orders.filter((order) => order.status === 'completed')
        setSummary({
          inStock: products.filter((product) => product.stock_quantity > 0).length,
          alerts: products.filter((product) => product.stock_status !== 'in_stock').length,
          revenue: completed.reduce((total, order) => total + Number(order.total), 0),
          orders: completed.length,
        })
      })
      .catch(() => { if (!controller.signal.aborted) setSummary(null) })
    return () => controller.abort()
  }, [activePage, connection, attempt, user])

  function refresh() { setConnection('checking'); setAttempt((value) => value + 1) }

  function onLogin(account: SessionUser) {
    setSessionError(''); setUser(account); setPage('overview'); window.location.hash = 'overview'; refresh()
  }
  async function signOut() {
    setSessionError('')
    try {
      await logout()
      setSummary(null); setUser(null); setPage('overview'); window.location.hash = 'overview'
    } catch (err) { setSessionError(err instanceof Error ? err.message : 'Unable to sign out.') }
  }

  if (!sessionReady) return <main className="login-form-panel"><p role="status">Checking your session…</p></main>
  if (!user && sessionError) return <main className="login-form-panel"><div className="card"><h2>Cannot connect to BizPulse</h2><p>{sessionError}</p><p>Retry in a moment. A hosted demo may take a short time to wake up.</p><button className="button" onClick={() => window.location.reload()}>Retry</button></div></main>
  if (!user) return <Login onLogin={onLogin} />

  const live = connection === 'online' ? summary : null

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-icon">B</span><span>BizPulse<small>Business workspace</small></span></div>
        <p className="nav-heading">WORKSPACE</p>
        {navigation.filter((item) => (item.page !== 'team' || isOwner) && (item.page !== 'analytics' || canSeeAnalytics)).map((item) => <a key={item.page} className={activePage === item.page ? 'nav-active' : 'nav-link'} href={'#' + item.page} aria-current={activePage === item.page ? 'page' : undefined}>{item.title}</a>)}
        <a className="nav-link" href="#roadmap">Development roadmap</a>
        <div className="sidebar-footer">{isDemo ? "PUBLIC DEMO" : "BUSINESS WORKSPACE"}<br /><span>Portfolio project · Phase 7</span></div>
      </aside>
      <main id="overview" className="main">
        <header className="header">
          <span className="eyebrow">WORKSPACE / {activePage.toUpperCase()}</span>
          <div className="account-bar"><div className={'status ' + connection} role="status"><span className="status-dot" />{connection === 'online' ? 'Backend connected' : connection === 'checking' ? 'Connecting...' : 'Backend offline'}</div><span className="account-label">{user.username} · {user.role}</span>{!isDemo && <button className="secondary-button" onClick={signOut}>Sign out</button>}</div>
        </header>
        {sessionError && <div className="feedback error" role="alert">{sessionError}</div>}
        {isDemo && <div className="feedback success" role="status">Public read-only demo · All business records are fictional. Owner and staff actions are available when running the source project locally.</div>}
        {activePage === 'inventory' ? <Products canEdit={isOwner} /> : activePage === 'customers' ? <Customers canDelete={isOwner} canEdit={!isDemo} /> : activePage === 'orders' ? <Orders canCancel={isOwner} canRecord={!isDemo} /> : activePage === 'team' ? <Team /> : activePage === 'analytics' ? <Analytics demoEnd={user.demo_end} /> : <>
          <section className="hero">
            <div className="hero-text"><p className="eyebrow">ANALYTICS WORKSPACE</p>
              <h1>Welcome, {user.username}.</h1>
              <p>Manage products, customers and sales in your secure workspace. Owner and staff have different permissions.</p>
            </div><a className="button" href={isDemo ? "#analytics" : "#orders"}>{isDemo ? "Explore analytics" : "Record a sale"}</a>
          </section>
          <section aria-labelledby="metrics-title">
            <h2 id="metrics-title">Business overview</h2>
            <div className="metrics">
              <article className="card metric"><p>Sales revenue</p><strong>{live ? currency(live.revenue) : '—'}</strong><small>Completed orders only</small></article>
              <article className="card metric"><p>Completed orders</p><strong>{live?.orders ?? '—'}</strong><small>Cancelled orders excluded</small></article>
              <article className="card metric"><p>Products in stock</p><strong>{live?.inStock ?? '—'}</strong><small>Live inventory count</small></article>
              <article className="card metric"><p>Stock alerts</p><strong>{live?.alerts ?? '—'}</strong><small>Low or out of stock</small></article>
            </div>
          </section>
          <section id="roadmap" className="roadmap" aria-labelledby="roadmap-title">
            <h2 id="roadmap-title">Development roadmap</h2>
            <div className="modules">
              {modules.map((module) => <article className="card module" key={module.name}><span className="tag">{module.label}</span><h3>{module.name}</h3><p>{module.detail}</p></article>)}
            </div>
          </section>
        </>}
        <footer>BizPulse · {isDemo ? "Public portfolio demo" : "Business workspace"} · <button className="text-button" onClick={refresh}>Check backend connection</button></footer>
      </main>
    </div>
  )
}

export default App


