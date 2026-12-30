import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { deleteCustomer, getCustomers, saveCustomer } from './api'
import type { Customer, CustomerInput } from './api'
import './Products.css'

const empty: CustomerInput = { name: '', email: '', phone: '' }

export default function Customers({ canDelete, canEdit = true }: { canDelete: boolean; canEdit?: boolean }) {
  const [customers, setCustomers] = useState<Customer[]>([])
  const [search, setSearch] = useState('')
  const [reload, setReload] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [form, setForm] = useState<CustomerInput>(empty)
  const [editing, setEditing] = useState<number | undefined>()
  const [showForm, setShowForm] = useState(false)
  const [busy, setBusy] = useState(false)
  const [pendingDelete, setPendingDelete] = useState<Customer | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    const timer = window.setTimeout(() => {
      setLoading(true)
      getCustomers(search, controller.signal)
        .then(setCustomers)
        .catch((err: Error) => { if (!controller.signal.aborted) setError(err.message) })
        .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    }, 180)
    return () => { controller.abort(); window.clearTimeout(timer) }
  }, [search, reload])

  function open(customer?: Customer) {
    setEditing(customer?.id)
    setForm(customer ? { name: customer.name, email: customer.email, phone: customer.phone } : { ...empty })
    setError('')
    setMessage('')
    setShowForm(true)
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError('')
    try {
      await saveCustomer(form, editing)
      setMessage(editing ? 'Customer updated.' : 'Customer added.')
      setShowForm(false); setSearch(''); setReload((value) => value + 1)
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to save customer.') }
    finally { setBusy(false) }
  }
  async function remove() {
    if (!pendingDelete) return
    setBusy(true); setError('')
    try {
      await deleteCustomer(pendingDelete.id)
      setMessage('Customer deleted.'); setReload((value) => value + 1)
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to delete customer.') }
    finally { setBusy(false); setPendingDelete(null) }
  }

  return <section className="inventory-page">
    <div className="inventory-heading"><div><p className="eyebrow">PHASE 03 · CUSTOMERS</p><h1>Customers</h1><p className="inventory-subtitle">Manage your customer directory and link sales to customers.</p></div>{canEdit && <button className="button" onClick={() => open()}>+ Add customer</button>}</div>
    {message && <div className="feedback success" role="status">{message}</div>}
    {error && <div className="feedback error" role="alert">{error} <button className="text-button" onClick={() => { setError(''); setReload((value) => value + 1) }}>Retry list</button></div>}
    {canEdit && showForm && <form className="card product-form" onSubmit={submit}>
      <div className="form-heading"><h2>{editing ? 'Edit customer' : 'Add customer'}</h2><button className="text-button" type="button" disabled={busy} onClick={() => setShowForm(false)}>Close</button></div>
      <div className="form-grid">
        <label>Name<input required maxLength={120} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Example Customer" /></label>
        <label>Email (optional)<input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
        <label>Phone (optional)<input type="tel" maxLength={25} value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></label>
      </div><div className="form-actions"><button className="secondary-button" type="button" disabled={busy} onClick={() => setShowForm(false)}>Cancel</button><button className="button" type="submit" disabled={busy}>{busy ? 'Saving…' : 'Save customer'}</button></div>
    </form>}
    {pendingDelete && <div className="card delete-confirm" role="alert"><div><strong>Delete {pendingDelete.name}?</strong><p>Customers with order history cannot be deleted.</p></div><div className="form-actions"><button className="secondary-button" disabled={busy} onClick={() => setPendingDelete(null)}>Cancel</button><button className="danger-button" disabled={busy} onClick={remove}>Yes, delete</button></div></div>}
    <div className="card inventory-table"><div className="inventory-toolbar"><div><h2>Customer directory</h2><p>{customers.length} customers</p></div><div className="filters"><label><span className="sr-only">Search customers</span><input type="search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search name, email, phone" /></label></div></div>
      {loading ? <p className="empty-state">Loading customers…</p> : customers.length === 0 ? <p className="empty-state">{search ? 'No matching customers.' : 'Add your first customer to start recording orders.'}</p> :
        <div className="table-scroll"><table><thead><tr><th>Name</th><th>Email</th><th>Phone</th><th>Added</th><th>Actions</th></tr></thead><tbody>{customers.map((customer) => <tr key={customer.id}><td><strong>{customer.name}</strong></td><td>{customer.email || '—'}</td><td>{customer.phone || '—'}</td><td>{new Date(customer.created_at).toLocaleDateString('en-IN')}</td><td><div className="row-actions">{canEdit && <button className="text-button" onClick={() => open(customer)}>Edit</button>}{canDelete && <button className="text-button danger-text" onClick={() => setPendingDelete(customer)}>Delete</button>}</div></td></tr>)}</tbody></table></div>}
    </div>
  </section>
}


