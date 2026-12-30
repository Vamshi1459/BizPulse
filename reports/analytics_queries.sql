-- BizPulse / PostgreSQL practice queries (read-only).
-- 1) Daily revenue, completed orders and average order value
SELECT (created_at AT TIME ZONE 'Asia/Kolkata')::date AS sales_date,
       SUM(total) AS revenue_inr,
       COUNT(*) AS completed_orders,
       ROUND(AVG(total), 2) AS average_order_value_inr
FROM api_order
WHERE status = 'completed'
GROUP BY sales_date
ORDER BY sales_date;

-- 2) Product performance from sale-time prices and costs
SELECT i.product_sku, i.product_name,
       SUM(i.quantity) AS units_sold,
       SUM(i.quantity * i.unit_price) AS revenue_inr,
       SUM(i.quantity * (i.unit_price - i.unit_cost)) AS gross_profit_inr
FROM api_orderitem i
JOIN api_order o ON i.order_id = o.id
WHERE o.status = 'completed'
GROUP BY i.product_sku, i.product_name
ORDER BY revenue_inr DESC;

-- 3) Customers with repeat purchases
SELECT o.customer_id, COUNT(*) AS completed_orders, SUM(o.total) AS revenue_inr
FROM api_order o
WHERE o.status = 'completed'
GROUP BY o.customer_id
HAVING COUNT(*) > 1
ORDER BY revenue_inr DESC;

-- 4) Low-stock alerts and inventory value
SELECT sku, name, stock_quantity, reorder_level,
       stock_quantity * cost_price AS stock_cost_value_inr
FROM api_product
WHERE stock_quantity <= reorder_level
ORDER BY stock_quantity, name;

-- 5) Cancellations by month
SELECT DATE_TRUNC('month', created_at AT TIME ZONE 'Asia/Kolkata')::date AS sales_month,
       COUNT(*) FILTER (WHERE status = 'completed') AS completed,
       COUNT(*) FILTER (WHERE status = 'cancelled') AS cancelled,
       ROUND(100.0 * COUNT(*) FILTER (WHERE status = 'cancelled') / NULLIF(COUNT(*), 0), 2) AS cancelled_pct
FROM api_order
GROUP BY sales_month
ORDER BY sales_month;

