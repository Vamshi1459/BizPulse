import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { cancelOrder, createOrder, getCustomers, getOrders, getProducts } from './api'
import type { Customer, Order, Product } from './api'
import './Products.css'
import './Orders.css'

type Line = { key: number; product: string; quantity: string }
const currency = (value: string | number) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(Number(value))
const initialLine: Line = { key: 1, product: '', quantity: '1' }

export default function Orders({ canCancel, canRecord = true }: { canCancel: boolean; canRecord?: boolean }) {
  const [orders, setOrders] = useState<Order[]>([])
  const [customers, setCustomers] = useState<Customer[]>([])
  const [products, setProducts] = useState<Product[]>([])
  const [customer, setCustomer] = useState('')
  const [lines, setLines] = useState<Line[]>([initialLine])
  const [nextKey, setNextKey] = useState(2)
  const [reload, setReload] = useState(0)
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [pendingCancel, setPendingCancel] = useState<Order | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    Promise.all([getOrders(controller.signal), getCustomers('', controller.signal), getProducts('', '', controller.signal)])
      .then(([orderData, customerData, productData]) => {
        setOrders(orderData); setCustomers(customerData); setProducts(productData)
      })
      .catch((err: Error) => { if (!controller.signal.aborted) setError(err.message) })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [reload])

  const available = products.filter((product) => product.stock_quantity > 0)
  const findProduct = (id: string) => products.find((product) => String(product.id) === id)
  const estimate = lines.reduce((sum, line) => sum + Number(findProduct(line.product)?.selling_price ?? 0) * (Number(line.quantity) || 0), 0)
  const canCreate = customers.length > 0 && available.length > 0 && !loading

  function openNew() {
    setCustomer(''); setLines([initialLine]); setNextKey(2)
    setError(''); setMessage(''); setShowForm(true)
  }

  function updateLine(key: number, field: 'product' | 'quantity', value: string) {
    setLines((current) => current.map((line) => line.key === key ? { ...line, [field]: value } : line))
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError('')
    try {
      const order = await createOrder({ customer: Number(customer), items: lines.map((line) => ({ product: Number(line.product), quantity: Number(line.quantity) })) })
      setMessage(order.number + ' created. Stock updated automatically.')
      setShowForm(false); setLoading(true); setReload((value) => value + 1)
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to create order.') }
    finally { setBusy(false) }
  }

  async function confirmCancel() {
    if (!pendingCancel) return
    setBusy(true); setError('')
    try {
      const order = await cancelOrder(pendingCancel.id)
      setMessage(order.number + ' cancelled. Stock restored.')
      setLoading(true); setReload((value) => value + 1)
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to cancel order.') }
    finally { setBusy(false); setPendingCancel(null) }
  }

  return <section className="inventory-page">
    <div className="inventory-heading"><div><p className="eyebrow">PHASE 03 · SALES</p><h1>Orders</h1><p className="inventory-subtitle">Record completed sales, deduct stock, and keep an order history.</p></div>{canRecord && <button className="button" disabled={!canCreate} onClick={openNew}>+ New order</button>}</div>
    {canRecord && !loading && !canCreate && <div className="card order-help"><strong>Ready to record a sale?</strong><p>Add at least one <a className="text-button" href="#customers">customer</a> and one <a className="text-button" href="#inventory">product in stock</a> to create an order.</p></div>}
    {message && <div className="feedback success" role="status">{message}</div>}
    {error && <div className="feedback error" role="alert">{error} <button className="text-button" onClick={() => {setError(''); setLoading(true); setReload((value) => value + 1)}}>Refresh data</button></div>}
    {canRecord && showForm && <form className="card order-form" onSubmit={submit}>
      <div className="form-heading"><h2>Record a new order</h2><button className="text-button" type="button" disabled={busy} onClick={() => setShowForm(false)}>Close</button></div>
      <label className="order-label">Customer<select required value={customer} onChange={(e) => setCustomer(e.target.value)}><option value="">Select customer</option>{customers.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
      <h3>Order items</h3>
      {lines.map((line) => {
        const product = findProduct(line.product)
        return <div className="order-line" key={line.key}>
          <label className="order-label">Product<select required value={line.product} onChange={(e) => updateLine(line.key, 'product', e.target.value)}><option value="">Choose product</option>{available.map((item) => <option key={item.id} value={item.id} disabled={lines.some((other) => other.key !== line.key && other.product === String(item.id))}>{item.name} · {item.stock_quantity} available</option>)}</select></label>
          <label className="order-label">Quantity<input type="number" required min="1" max={Math.min(product?.stock_quantity ?? 1000000, 1000000)} step="1" value={line.quantity} onChange={(e) => updateLine(line.key, 'quantity', e.target.value)} /></label>
          <div className="line-price"><span>Subtotal</span><strong>{currency(Number(product?.selling_price ?? 0) * (Number(line.quantity) || 0))}</strong></div>
          <button className="text-button danger-text" type="button" disabled={lines.length === 1 || busy} onClick={() => setLines((current) => current.filter((item) => item.key !== line.key))}>Remove</button>
        </div>
      })}
      <button className="secondary-button" type="button" disabled={lines.length >= Math.min(available.length, 50) || busy} onClick={() => { setLines((current) => [...current, { key: nextKey, product: '', quantity: '1' }]); setNextKey((value) => value + 1) }}>+ Add item</button>
      <div className="order-total"><div><span>Estimated order total</span><strong>{currency(estimate)}</strong><small>Final amount uses current prices on the server.</small></div><div className="form-actions"><button className="secondary-button" type="button" disabled={busy} onClick={() => setShowForm(false)}>Cancel</button><button className="button" type="submit" disabled={busy}>{busy ? 'Recording…' : 'Complete order'}</button></div></div>
    </form>}
    {pendingCancel && <div className="card delete-confirm" role="alert"><div><strong>Cancel {pendingCancel.number}?</strong><p>This restores its inventory and keeps the cancelled order history.</p></div><div className="form-actions"><button className="secondary-button" disabled={busy} onClick={() => setPendingCancel(null)}>Keep order</button><button className="danger-button" disabled={busy} onClick={confirmCancel}>Yes, cancel order</button></div></div>}
    <div className="card inventory-table"><div className="inventory-toolbar"><div><h2>Order history</h2><p>{orders.length} orders</p></div></div>
      {loading ? <p className="empty-state">Loading orders…</p> : orders.length === 0 ? <p className="empty-state">No orders yet. Your completed sales will appear here.</p> :
        <div className="table-scroll"><table><thead><tr><th>Order</th><th>Customer</th><th>Items</th><th>Total</th><th>Status</th><th>Action</th></tr></thead><tbody>{orders.map((order) => <tr key={order.id}><td><strong>{order.number}</strong><small>{new Date(order.created_at).toLocaleString('en-IN')}</small></td><td>{order.customer_name}</td><td><details><summary>{order.items.length} product(s)</summary><ul className="order-item-list">{order.items.map((item) => <li key={item.id}>{item.product_name} × {item.quantity} · {currency(item.line_total)}</li>)}</ul></details></td><td>{currency(order.total)}</td><td><span className={'stock-badge ' + (order.status === 'completed' ? 'in_stock' : 'out_of_stock')}>{order.status}</span></td><td>{canCancel && order.status === 'completed' ? <button className="text-button danger-text" onClick={() => setPendingCancel(order)}>Cancel order</button> : '—'}</td></tr>)}</tbody></table></div>}
    </div>
  </section>
}


