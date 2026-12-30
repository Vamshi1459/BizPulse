"""Generate reproducible, fictional sales lines for portfolio demonstrations."""
from pathlib import Path
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import csv
import random
from zoneinfo import ZoneInfo

rng = random.Random(42)
report_dir = Path(__file__).resolve().parent
target = report_dir / "demo_sales.csv"
tz = ZoneInfo("Asia/Kolkata")
products = [
    ("NB-001", "Notebook", 3500, 5000),
    ("PEN-002", "Gel Pen", 1200, 2500),
    ("BAG-003", "Laptop Bag", 65000, 99900),
    ("BOT-004", "Water Bottle", 18000, 29900),
    ("USB-005", "USB Cable", 9000, 19900),
    ("MAT-006", "Desk Mat", 24000, 39900),
    ("MOU-007", "Wireless Mouse", 39000, 64900),
    ("ORG-008", "Desk Organizer", 22000, 34900),
]


def money(cents):
    return f"{Decimal(cents) / 100:.2f}"


fields = ["order_id", "order_number", "order_date_ist", "customer_id", "product_id", "sku", "product_name", "quantity", "unit_price_inr", "unit_cost_inr", "revenue_inr", "gross_profit_inr", "status"]
start = datetime(2026, 9, 1, 9, tzinfo=tz)
with target.open("w", newline="", encoding="utf-8") as output:
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    order_id = 0
    for day in range(120):
        for _ in range(rng.randint(1, 6)):
            order_id += 1
            created = start + timedelta(days=day, hours=rng.randint(0, 10), minutes=rng.randint(0, 59))
            customer = rng.randint(1, 45)
            status = "cancelled" if rng.random() < 0.08 else "completed"
            for product_index in rng.sample(range(len(products)), rng.randint(1, 3)):
                sku, name, cost, price = products[product_index]
                qty = rng.randint(1, 4)
                writer.writerow({
                    "order_id": order_id, "order_number": f"DEMO-{order_id:06d}",
                    "order_date_ist": created.isoformat(), "customer_id": customer,
                    "product_id": product_index + 1, "sku": sku, "product_name": name,
                    "quantity": qty, "unit_price_inr": money(price), "unit_cost_inr": money(cost),
                    "revenue_inr": money(price * qty), "gross_profit_inr": money((price - cost) * qty),
                    "status": status,
                })
print(f"Created fictional demo data: {target.name} ({order_id} orders).")

