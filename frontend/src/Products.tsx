import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { deleteProduct, getProducts, saveProduct } from './api'
import type { Product, ProductInput } from './api'
import './Products.css'

type FormValues = Record<keyof ProductInput, string>
const emptyForm: FormValues = {
  sku: '', name: '', category: '', cost_price: '', selling_price: '',
  stock_quantity: '0', reorder_level: '5',
}
const price = (value: string | number) =>
  new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(Number(value))

export default function Products({ canEdit }: { canEdit: boolean }) {
  const [products, setProducts] = useState<Product[]>([])
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState('')
  const [reload, setReload] = useState(0)
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [message, setMessage] = useState('')
  const [form, setForm] = useState<FormValues>(emptyForm)
  const [editing, setEditing] = useState<number | null>(null)
  const [showForm, setShowForm] = useState(false)
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)
  const [pendingDelete, setPendingDelete] = useState<Product | null>(null)
  const [deleting, setDeleting] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    const timer = window.setTimeout(() => {
      setLoading(true)
      setLoadError('')
      getProducts(search, filter, controller.signal)
        .then(setProducts)
        .catch((error: Error) => { if (!controller.signal.aborted) setLoadError(error.message) })
        .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    }, 180)
    return () => { controller.abort(); window.clearTimeout(timer) }
  }, [search, filter, reload])

  const change = (field: keyof FormValues, value: string) =>
    setForm((previous) => ({ ...previous, [field]: value }))

  function openNew() {
    setEditing(null)
    setForm({ ...emptyForm })
    setFormError('')
    setMessage('')
    setShowForm(true)
  }

  function openEdit(product: Product) {
    setEditing(product.id)
    setForm({
      sku: product.sku, name: product.name, category: product.category,
      cost_price: product.cost_price, selling_price: product.selling_price,
      stock_quantity: String(product.stock_quantity), reorder_level: String(product.reorder_level),
    })
    setFormError('')
    setMessage('')
    setShowForm(true)
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError('')
    setSaving(true)
    try {
      await saveProduct({
        ...form,
        stock_quantity: Number(form.stock_quantity),
        reorder_level: Number(form.reorder_level),
      }, editing ?? undefined)
      setMessage(editing ? 'Product updated successfully.' : 'Product added successfully.')
      if (!editing) { setSearch(''); setFilter('') }
      setShowForm(false)
      setReload((value) => value + 1)
    } catch (error) {
      setFormError(error instanceof Error ? error.message : 'Unable to save product.')
    } finally {
      setSaving(false)
    }
  }

  async function confirmDelete() {
    if (!pendingDelete) return
    setDeleting(true)
    setLoadError('')
    try {
      await deleteProduct(pendingDelete.id)
      setMessage(pendingDelete.name + ' was deleted.')
      setPendingDelete(null)
      setReload((value) => value + 1)
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : 'Unable to delete product.')
      setPendingDelete(null)
    } finally {
      setDeleting(false)
    }
  }

  return (
    <section className="inventory-page" aria-labelledby="inventory-title">
      <div className="inventory-heading">
        <div><p className="eyebrow">PHASE 02 · INVENTORY</p><h1 id="inventory-title">Products &amp; inventory</h1>
          <p className="inventory-subtitle">Manage your product catalog, prices and stock levels.</p></div>
        {canEdit && <button className="button" onClick={openNew}>+ Add product</button>}
      </div>
      {message && <div className="feedback success" role="status">{message}</div>}
      {loadError && <div className="feedback error" role="alert">{loadError} <button className="text-button" onClick={() => setReload((value) => value + 1)}>Retry</button></div>}
      {showForm && <form className="card product-form" onSubmit={submit}>
        <div className="form-heading"><h2>{editing ? 'Edit product' : 'Add a new product'}</h2><button className="text-button" type="button" onClick={() => setShowForm(false)} disabled={saving}>Close</button></div>
        {formError && <div className="feedback error" role="alert">{formError}</div>}
        <div className="form-grid">
          <label>Product name<input required maxLength={120} value={form.name} onChange={(e) => change('name', e.target.value)} placeholder="e.g. A5 Notebook" /></label>
          <label>SKU (unique code)<input required maxLength={40} value={form.sku} onChange={(e) => change('sku', e.target.value)} placeholder="e.g. NB-001" /></label>
          <label>Category<input required maxLength={80} value={form.category} onChange={(e) => change('category', e.target.value)} placeholder="e.g. Stationery" /></label>
          <label>Cost price (₹)<input required type="number" min="0" step="0.01" max="9999999999.99" value={form.cost_price} onChange={(e) => change('cost_price', e.target.value)} /></label>
          <label>Selling price (₹)<input required type="number" min="0" step="0.01" max="9999999999.99" value={form.selling_price} onChange={(e) => change('selling_price', e.target.value)} /></label>
          <label>Quantity in stock<input required type="number" min="0" max="2147483647" step="1" value={form.stock_quantity} onChange={(e) => change('stock_quantity', e.target.value)} /></label>
          <label>Low-stock threshold<input required type="number" min="0" max="2147483647" step="1" value={form.reorder_level} onChange={(e) => change('reorder_level', e.target.value)} /></label>
        </div>
        <div className="form-actions"><button className="secondary-button" type="button" onClick={() => setShowForm(false)} disabled={saving}>Cancel</button><button className="button" type="submit" disabled={saving}>{saving ? 'Saving…' : editing ? 'Save changes' : 'Create product'}</button></div>
      </form>}
      {pendingDelete && <div className="card delete-confirm" role="alert">
        <div><strong>Delete {pendingDelete.name}?</strong><p>This permanently removes the product from your local inventory.</p></div>
        <div className="form-actions"><button className="secondary-button" onClick={() => setPendingDelete(null)} disabled={deleting}>Cancel</button><button className="danger-button" onClick={confirmDelete} disabled={deleting}>{deleting ? 'Deleting…' : 'Yes, delete'}</button></div>
      </div>}
      <div className="card inventory-table">
        <div className="inventory-toolbar"><div><h2>Product catalog</h2><p>{loading ? 'Loading…' : products.length + (products.length === 1 ? ' product' : ' products')}</p></div>
          <div className="filters"><label><span className="sr-only">Search products</span><input type="search" placeholder="Search name, SKU, category" value={search} onChange={(e) => setSearch(e.target.value)} /></label><label><span className="sr-only">Stock status</span><select value={filter} onChange={(e) => setFilter(e.target.value)}><option value="">All stock statuses</option><option value="in_stock">In stock</option><option value="low_stock">Low stock</option><option value="out_of_stock">Out of stock</option></select></label></div>
        </div>
        {loading ? <p className="empty-state" role="status">Loading products…</p> : loadError ? <p className="empty-state">Unable to load the catalog.</p> : products.length === 0 ? <div className="empty-state"><strong>{search || filter ? 'No matching products' : 'No products yet'}</strong><p>{search || filter ? 'Try a different search or filter.' : 'Use Add product to create your first inventory item.'}</p></div> :
          <div className="table-scroll"><table><thead><tr><th scope="col">Product</th><th scope="col">Category</th><th scope="col">Cost</th><th scope="col">Selling price</th><th scope="col">Stock</th><th scope="col">Status</th><th scope="col">Actions</th></tr></thead>
            <tbody>{products.map((product) => <tr key={product.id}><td><strong>{product.name}</strong><small>{product.sku}</small></td><td>{product.category}</td><td>{price(product.cost_price)}</td><td>{price(product.selling_price)}</td><td>{product.stock_quantity}</td><td><span className={'stock-badge ' + product.stock_status}>{product.stock_status.replaceAll('_', ' ')}</span></td><td>{canEdit ? <div className="row-actions"><button className="text-button" aria-label={'Edit ' + product.name} onClick={() => openEdit(product)}>Edit</button><button className="text-button danger-text" aria-label={'Delete ' + product.name} onClick={() => setPendingDelete(product)}>Delete</button></div> : <span>Read only</span>}</td></tr>)}</tbody>
          </table></div>}
      </div>
    </section>
  )
}


