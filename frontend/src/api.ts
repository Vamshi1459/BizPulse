export type StockStatus = 'in_stock' | 'low_stock' | 'out_of_stock'

export interface ProductInput {
  sku: string
  name: string
  category: string
  cost_price: string
  selling_price: string
  stock_quantity: number
  reorder_level: number
}

export interface Product extends ProductInput {
  id: number
  stock_status: StockStatus
  created_at: string
  updated_at: string
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const headers = new Headers(options?.headers)
  headers.set('Content-Type', 'application/json')
  const method = options?.method ?? 'GET'
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method)) {
    const cookie = document.cookie.split('; ').find((item) => item.startsWith('csrftoken='))
    if (cookie) headers.set('X-CSRFToken', decodeURIComponent(cookie.substring('csrftoken='.length)))
  }
  const response = await fetch(url, {
    ...options,
    headers,
    credentials: 'same-origin',
    cache: 'no-store',
  })
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    const message = error && typeof error === 'object'
      ? Object.entries(error).map(([field, value]) => field + ': ' + String(value)).join(' · ')
      : 'Request failed (' + response.status + ')'
    throw new Error(message)
  }
  if (response.status === 204) return undefined as T
  return response.json()
}

export function getProducts(search = '', status = '', signal?: AbortSignal) {
  const params = new URLSearchParams()
  if (search) params.set('search', search)
  if (status) params.set('stock_status', status)
  return request<Product[]>('/api/products/?' + params.toString(), { signal })
}

export function saveProduct(product: ProductInput, id?: number) {
  return request<Product>(id ? '/api/products/' + id + '/' : '/api/products/', {
    method: id ? 'PUT' : 'POST',
    body: JSON.stringify(product),
  })
}

export function deleteProduct(id: number) {
  return request<void>('/api/products/' + id + '/', { method: 'DELETE' })
}



export interface CustomerInput { name: string; email: string; phone: string }
export interface Customer extends CustomerInput { id: number; created_at: string }
export interface OrderItem {
  id: number; product: number; product_name: string; product_sku: string
  quantity: number; unit_price: string; unit_cost: string; line_total: string
}
export interface Order {
  id: number; number: string; customer: number; customer_name: string
  status: 'completed' | 'cancelled'; total: string; created_at: string
  cancelled_at: string | null; items: OrderItem[]
}
export interface OrderInput { customer: number; items: { product: number; quantity: number }[] }

export function getCustomers(search = '', signal?: AbortSignal) {
  return request<Customer[]>('/api/customers/?' + new URLSearchParams({ search }).toString(), { signal })
}
export function saveCustomer(customer: CustomerInput, id?: number) {
  return request<Customer>(id ? '/api/customers/' + id + '/' : '/api/customers/', {
    method: id ? 'PUT' : 'POST', body: JSON.stringify(customer),
  })
}
export function deleteCustomer(id: number) {
  return request<void>('/api/customers/' + id + '/', { method: 'DELETE' })
}
export function getOrders(signal?: AbortSignal) {
  return request<Order[]>('/api/orders/', { signal })
}
export function createOrder(order: OrderInput) {
  return request<Order>('/api/orders/', { method: 'POST', body: JSON.stringify(order) })
}
export function cancelOrder(id: number) {
  return request<Order>('/api/orders/' + id + '/cancel/', { method: 'POST' })
}




export interface SessionUser { id: number; username: string; role: 'owner' | 'staff' | 'demo'; demo_end?: string | null }
interface SessionResponse { user: SessionUser | null }
export interface StaffMember { id: number; username: string; is_active: boolean; date_joined: string }

export function getSession(signal?: AbortSignal) {
  return request<SessionResponse>('/api/auth/session/', { signal })
}
export function login(username: string, password: string) {
  return request<SessionResponse>('/api/auth/login/', { method: 'POST', body: JSON.stringify({ username, password }) })
}
export function logout() {
  return request<SessionResponse>('/api/auth/logout/', { method: 'POST' })
}
export function getTeam(signal?: AbortSignal) {
  return request<StaffMember[]>('/api/team/', { signal })
}
export function createStaff(username: string, password: string) {
  return request<StaffMember>('/api/team/', { method: 'POST', body: JSON.stringify({ username, password }) })
}
export function setStaffActive(id: number, active: boolean) {
  return request<StaffMember>('/api/team/' + id + '/' + (active ? 'activate/' : 'deactivate/'), { method: 'POST' })
}



export interface AnalyticsReport {
  range: { start: string; end: string; timezone: string }
  kpis: {
    revenue: string; gross_profit: string; gross_margin_percent: string | null
    average_order_value: string; completed_orders: number; cancelled_orders: number
    unique_customers: number; units_sold: number
  }
  daily: { date: string; revenue: string; orders: number }[]
  top_products: { product_id: number; product_name: string; product_sku: string; revenue: string; units: number }[]
  inventory: { cost_value: string; units: number; low_stock: number; out_of_stock: number }
}
export function getAnalytics(start: string, end: string, signal?: AbortSignal) {
  return request<AnalyticsReport>('/api/analytics/?' + new URLSearchParams({ start, end }).toString(), { signal })
}
export function analyticsExportUrl(start: string, end: string) {
  return '/api/analytics/export/?' + new URLSearchParams({ start, end }).toString()
}

