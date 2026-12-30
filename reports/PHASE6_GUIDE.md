# Phase 6 — PostgreSQL, Pandas and Power BI

## Status
The local PostgreSQL migration is verified and the Power BI Desktop report is complete. Use the PostgreSQL launcher for the migrated database; SQLite is still available for a fresh demo. Keep the existing SQLite database and backups private; they contain account credentials in hashed form.

## A. PostgreSQL setup (Windows)

1. Download the supported Windows installer from https://www.postgresql.org/download/windows/. PostgreSQL 17 or 18 is suitable for Django 5.2. Install PostgreSQL Server, pgAdmin and command-line tools. Set a strong local PostgreSQL administrator password yourself, keep port 5432 (unless already used), and do not enable remote access.
2. Open **SQL Shell (psql)**. Connect to localhost, database postgres, port 5432, user postgres, using your administrator password.
3. Create a dedicated non-superuser role and database:

```sql
CREATE ROLE bizpulse_app LOGIN;
\password bizpulse_app
CREATE DATABASE bizpulse OWNER bizpulse_app;
```

The backslash password command prompts you privately. The database must be empty. Database ownership grants the required schema permissions; this role is not a PostgreSQL superuser.

## B. Copy your local project database safely

Stop the Django backend (Ctrl+C in its terminal). Leave the frontend terminal running. Do not modify the old SQLite database or use the app while copying. In the backend terminal:

```powershell
cd backend
uv run python scripts/backup_sqlite.py
$env:BIZPULSE_SQLITE_SOURCE = (Get-ChildItem .\backups\*.sqlite3 | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
$env:BIZPULSE_DB_ENGINE = 'postgres'
$env:BIZPULSE_DB_NAME = 'bizpulse'
$env:BIZPULSE_DB_USER = 'bizpulse_app'
$env:BIZPULSE_DB_HOST = '127.0.0.1'
$env:BIZPULSE_DB_PORT = '5432'
$secret = Read-Host 'BizPulse PostgreSQL role password' -AsSecureString
$env:BIZPULSE_DB_PASSWORD = [System.Net.NetworkCredential]::new('', $secret).Password
uv run python manage.py migrate
uv run python manage.py copy_sqlite_to_postgres
uv run python manage.py check
uv run python manage.py runserver
```

Run each command in order; stop if any fails. The copy command refuses a nonempty target, uses a private read-only backup as its source, copies users/groups/products/customers/orders/items in one target transaction, resets IDs and verifies counts. Account password hashes are copied in memory rather than exported to JSON files. Log into BizPulse again after the switch and compare products, customer counts, orders and analytics before using the PostgreSQL version. The frontend does not need changes.

To revert to the existing SQLite database **before entering new records in PostgreSQL**, stop the backend and clear the engine setting in that terminal:

```powershell
Remove-Item Env:BIZPULSE_DB_ENGINE
Remove-Item Env:BIZPULSE_DB_PASSWORD
uv run python manage.py runserver
```

Never copy new records between databases arbitrarily. After you start entering orders in PostgreSQL, the databases will diverge. For subsequent PostgreSQL startups, run `uv run python scripts/run_postgres.py` from the backend directory and enter the application role password privately. The launcher configures the database automatically. Never commit DB credentials, SQLite files, backups or production data.

### SQL practice

Open `reports/analytics_queries.sql` in pgAdmin Query Tool after migration. Run each read-only query and compare with BizPulse. Learn joins, aggregations, HAVING, date grouping, conditional aggregation, and stock value calculations.

## C. Pandas analysis (available now)

A seeded fictional sales generator creates a 120-day dataset, with completed and cancelled orders, without touching the live database. From the backend terminal:

```powershell
uv run python ..\reports\generate_demo_sales.py
uv run python ..\reports\analyze_sales.py ..\reports\demo_sales.csv
```

Outputs in `reports/output`:
- `powerbi_sales.csv` — validated sales lines with recognized revenue and profit.
- `daily_sales.csv` — daily totals.
- `top_products.csv` — product performance.
- `kpis.csv` — totals for checking the dashboard.

The analysis loads CSV data, validates required fields, dates, unique order/product rows, and prices × quantities, removes cancelled sales from recognized revenue, groups using Pandas, and reconciles totals. This is synthetic portfolio data, not your actual business database.

To analyze a real completed-sales export, use the same script with the exported download path and a **private** output folder:

```powershell
uv run python ..\reports\analyze_sales.py 'C:\path\to\bizpulse-sales.csv' --output ..\reports\private-output
```

The sales CSV contains completed orders. The separate All Orders CSV includes cancellations and original vs recognized revenue for auditing; it is not a line-item sales file.

## D. Power BI Desktop (requires installation)

Official instructions: https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop

1. Install the free Power BI Desktop application, preferably via Microsoft Store. Open it, choose **Get data → Text/CSV** and select `reports\output\powerbi_sales.csv (inside your local BizPulse project folder)`.
2. Choose Transform Data. Name the table `Sales`. Confirm sales_date is Date; quantity and units_sold are Whole Number; recognized_revenue_inr and recognized_profit_inr are Fixed Decimal Number or Decimal Number; order_id and product_id are identifiers, not totals. Choose Close & Apply.
3. In the report add these DAX measures (Modeling → New measure):

```dax
Revenue = SUM(Sales[recognized_revenue_inr])
Gross Profit = SUM(Sales[recognized_profit_inr])
Gross Margin = DIVIDE([Gross Profit], [Revenue])
Completed Orders = CALCULATE(DISTINCTCOUNT(Sales[order_id]), Sales[status] = "completed")
Cancelled Orders = CALCULATE(DISTINCTCOUNT(Sales[order_id]), Sales[status] = "cancelled")
Average Order Value = DIVIDE([Revenue], [Completed Orders])
Units Sold = SUM(Sales[units_sold])
```

Format Revenue, Gross Profit and Average Order Value as INR currency; Gross Margin as percentage; order and units measures as whole numbers.
4. Add four KPI cards (Revenue, Gross Profit, Completed Orders, Average Order Value); line chart (sales_date, Revenue); bar chart (product_name, Revenue, sorted descending); a card for Cancelled Orders; a date slicer using sales_date; and a product slicer. Use the fictional data only for the public portfolio.
5. Compare the overall figures to `reports/output/kpis.csv`, then save as `reports/BizPulse-Sales.pbix`.

The report has been saved as BizPulse-Sales.pbix with seven KPI measures, daily revenue, product revenue ranking, and interactive date and product slicers. Both slicers were tested and reset to the full dataset. Revenue, gross profit, margin and order counts reconcile with the Pandas output. For a public portfolio, use synthetic data and avoid publishing customer information or database credentials.

