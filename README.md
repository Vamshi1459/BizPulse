# BizPulse

A business management and analytics portfolio application for small retailers.

**[Live portfolio demo](https://bizpulse-demo.onrender.com/)** | [Power BI sales report](reports/BizPulse-Sales.pbix)

The public demo uses fictional records and read-only visitor access. It runs on free hosting and may need a short cold start after inactivity. Run the source locally to try full owner and staff workflows.

## Phase 1: Project foundation

- React + TypeScript (Vite) frontend
- Python 3.13 + Django 5.2 LTS + Django REST Framework backend
- PostgreSQL for the migrated local database; SQLite remains an optional demo backend
- First endpoint: GET /api/health/

### Run locally (Windows / PowerShell)

Open two terminals from this project folder:

Backend (PostgreSQL, after the one-time setup and migration in Phase 6):
```powershell
cd backend
uv sync
uv run python scripts/init_dev_secret.py
uv run python scripts/run_postgres.py
```

Enter your PostgreSQL application role password privately. For a fresh SQLite-only demo, use `uv run python manage.py migrate` and `uv run python manage.py runserver` instead.

Frontend:
```powershell
cd frontend
npm install
npm run dev
```

Open the URL printed by Vite. The development frontend will proxy /api requests to localhost:8000.

## Development roadmap

1. Foundation: setup, API connection, initial dashboard layout.
2. Product and inventory management: categories, SKUs, stock levels, validation.
3. Customers and orders: relational models and transactions.
4. Authentication and permissions: owner/staff access.
5. Analytics: revenue, order trends, stock alerts, filters, CSV reports.
6. PostgreSQL migration, data analysis using Pandas/SQL, Power BI reporting.
7. Automated tests, accessibility, deployment, demo dataset and GitHub documentation.

Use fictional demo business data only. No external services or real customer records are required.


## Phase 2: Product and inventory management

The inventory module stores products in SQLite and provides create, read, update and delete (CRUD) actions. It is local development only until the authentication phase.

### Files to study in order

1. `backend/api/models.py`: Product fields, database constraints, SKU normalization, and derived stock status.
2. `backend/api/serializers.py`: converts Product instances into JSON and validates incoming values (including unique SKUs).
3. `backend/api/views.py`: ModelViewSet handles CRUD, search, sorting and stock filtering.
4. `backend/api/urls.py`: maps HTTP requests to the viewset with a DRF router.
5. `backend/api/migrations/0001_initial.py`: database table creation, generated from the model.
6. `frontend/src/api.ts`: TypeScript types and HTTP client.
7. `frontend/src/Products.tsx`: inventory table, controlled form, validation messages, filters and deletion confirmation.
8. `frontend/src/Products.css`: custom responsive styles.
9. `backend/api/tests.py`: automated tests for CRUD, invalid data and search/filter behavior.

### API examples

- `GET /api/products/` lists products.
- `POST /api/products/` creates a product with JSON.
- `GET /api/products/?search=notebook` searches SKU, name and category.
- `GET /api/products/?stock_status=low_stock` filters stock status.
- `PUT /api/products/1/` replaces product values; `PATCH` updates individual values.
- `DELETE /api/products/1/` deletes a product; the UI asks for confirmation.

Try a fictional product: Notebook, SKU NB-001, Stationery, cost 35, selling price 50, stock quantity 12, low-stock threshold 5. Edit stock to 3 and see the low-stock badge, then try searching and deleting the example.

Run backend checks from `backend` with `uv run python manage.py test api`. Run frontend checks from `frontend` with `npm run build` and `npm run lint`.

## Phase 3: Customer and order management

### Data relationships

- Customer → Order: one customer can have many orders.
- Order → OrderItem: one order contains one or more line items.
- Product → OrderItem: a product can appear on many orders. Order items keep the sale-time price, cost, name and SKU so later product edits never alter order history.

`backend/api/services.py` contains the checkout and cancellation logic. `transaction.atomic()` means every stock update and order write succeeds together or is rolled back. The conditional `F()` expression prevents selling more than available stock. Cancellation restores stock only once and keeps the order record. The protected foreign keys preserve history.

### API

- `GET/POST /api/customers/` list and create customers; detail routes support changes and deletion unless the customer has order history.
- `GET/POST /api/orders/` lists and creates completed orders; `GET /api/orders/{id}/` retrieves an order.
- `POST /api/orders/{id}/cancel/` cancels and restores stock once. There is no order delete endpoint.

Frontend: `Customers.tsx` manages the directory; `Orders.tsx` builds the order form and history; `api.ts` defines API calls and TypeScript data interfaces. The dashboard counts completed orders and their revenue; cancelled orders are excluded. No real payments are processed.

### Practice scenario

Create a fictional customer named Demo Customer. If Notebook (NB-001) has 3 units at 50 rupees each, create an order for 2 units. Expect a 100 rupee total, 1 unit remaining and one completed order on the dashboard. Cancel it and confirm stock returns to 3; the order history remains and revenue excludes it.

## Phase 4: Login and role-based access

Create your own local owner account in a separate terminal:

```powershell
cd backend
uv run python manage.py createsuperuser
```

Enter a username and a strong, unique password directly in the terminal (it is not displayed). Sign in at the Vite URL. No default credentials are provided. Use Team access to create or deactivate staff accounts.

| Action | Owner | Staff |
|---|---|---|
| View products, customers, orders and dashboard | Yes | Yes |
| Create/edit/delete products | Yes | No |
| Create/edit customers | Yes | Yes |
| Delete customers | Yes (no order history) | No |
| Record orders | Yes | Yes |
| Cancel orders | Yes | No |
| Manage staff | Yes | No |

### What to study

- `backend/api/auth_views.py` uses Django authentication and server-side sessions. Passwords are hashed by Django. CSRF protection applies to login, logout and authenticated writes.
- `backend/api/permissions.py` enforces the actual role permissions; hiding UI buttons alone would not secure an API.
- `backend/api/team.py` allows owners to provision staff and disable access; staff passwords are write-only.
- `frontend/src/api.ts` reads the CSRF cookie and sends it in the X-CSRFToken header for unsafe requests. The session cookie is HTTP-only.
- `frontend/src/Login.tsx`, `Team.tsx` and `App.tsx` handle the signed-in interface and role-specific controls.
- `backend/api/test_auth.py` proves anonymous access is rejected, staff permissions are restricted, owners can manage staff, login requires a CSRF token, and logout ends the session.

This is local-development security. Before public deployment, configure HTTPS, production host/origin settings, DEBUG=False, a deployment secret, rate limiting and appropriate logging. The local secret key and SQLite file are excluded from version control.

## Phase 5: Sales analytics and CSV export

Sign in as the owner and open Sales analytics. Choose a date range (up to 366 days, inclusive, in India Standard Time). Reports exclude cancelled orders from revenue, gross profit, customer count and units sold; cancellation counts refer to orders created in the selected period. Current inventory is a snapshot, not a historical date-filtered value.

### KPIs and calculations

- Revenue = sum of completed order totals.
- Gross profit = revenue minus the historical product cost of items sold (not net profit; no overhead or taxes modeled).
- Gross margin = gross profit / revenue × 100 (undefined when revenue is zero).
- Average order value = revenue / completed order count.
- Top products = grouped line-item revenue, based on their saved sale-time SKU and name.
- Inventory cost value = sum of current stock quantity × current unit cost.

### Implementation

`backend/api/analytics.py` uses SQL-backed Django ORM aggregations (`Sum`, `Count`, `F`, `TruncDate`) and date-range filtering. The report fills missing dates with zero for the chart. `GET /api/analytics/?start=YYYY-MM-DD&end=YYYY-MM-DD` returns dashboard data; `GET /api/analytics/export/` uses the same filters to export completed order lines as CSV. Customer IDs are included rather than contact information; potentially dangerous spreadsheet formulas in free text are escaped. Both endpoints are owner-only.

`frontend/src/Analytics.tsx` displays the period controls, KPI cards, interactive daily revenue chart, top products and stock snapshot. `frontend/src/Analytics.css` styles the responsive layout. `backend/api/test_analytics.py` verifies profit, date boundaries, cancelled orders, CSV contents, formula escaping and access restrictions.

Try exporting the CSV into Excel or Power BI, and reconcile its revenue/profit totals with the analytics screen. With one completed sale of two Notebooks sold at 50 rupees and unit cost 35, revenue is 100, gross profit is 30, and gross margin is 30%. Cancelling removes that sale from the report.

## Phase 6: PostgreSQL, Pandas and Power BI reporting

See [Phase 6 guide](reports/PHASE6_GUIDE.md). The PostgreSQL settings and guarded migration command are ready. The local migration has been verified against the SQLite snapshot. The Pandas analysis and fictional Power BI-ready dataset are available in `reports/`. The analytics page also includes an All Orders CSV export with cancelled order status and zero recognized revenue for cancelled orders.

### Start the migrated PostgreSQL backend

After the one-time database setup and migration, open a terminal:

```powershell
cd backend
uv run python scripts/run_postgres.py
```

Enter the password for your local PostgreSQL application role when prompted. This launcher always selects PostgreSQL and does not store credentials or change Windows settings. Run Django management commands through it too, for example `uv run python scripts/run_postgres.py check`. Do not start the old SQLite backend by mistake. The frontend startup command remains unchanged.
The completed synthetic Power BI report is [BizPulse-Sales.pbix](reports/BizPulse-Sales.pbix). Open it in Power BI Desktop to explore seven KPI measures, daily revenue, product revenue ranking and interactive date/product filters. To refresh on a different computer, point the Sales query at reports/output/powerbi_sales.csv. The report deliberately uses fictional data rather than live customer records.

## Phase 7: Production demo deployment

See [deployment instructions](DEPLOYMENT.md). The Docker build serves the React app and Django API from one HTTPS origin. The public demo uses an isolated fictional database, read-only visitor access, and no local credentials. Local owner/staff functionality is preserved.
