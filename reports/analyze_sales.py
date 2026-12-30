"""Clean/validate sales CSV data and produce tables for Excel and Power BI."""
import argparse
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd

REQUIRED = {
    "order_id", "order_number", "order_date_ist", "customer_id", "product_id",
    "sku", "product_name", "quantity", "unit_price_inr", "unit_cost_inr",
    "revenue_inr", "gross_profit_inr",
}


def cents(value):
    """Convert exact decimal rupee text to integer paise."""
    try:
        parsed = Decimal(value)
        scaled = parsed * 100
        if not parsed.is_finite() or scaled != scaled.to_integral_value():
            raise ValueError
        return int(scaled)
    except (InvalidOperation, ValueError, OverflowError):
        raise ValueError(f"Invalid money value: {value!r}") from None


def rupees(value):
    return float(Decimal(int(value)) / 100)


def analyze(source: Path, output: Path):
    frame = pd.read_csv(source, dtype=str, keep_default_na=False)
    missing = REQUIRED - set(frame.columns)
    if missing:
        raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
    if "status" not in frame:
        # The BizPulse completed sales export contains only completed orders.
        frame["status"] = "completed"
    if not frame["status"].isin(["completed", "cancelled"]).all():
        raise ValueError("Invalid order status")
    if frame.duplicated(["order_id", "product_id"]).any():
        raise ValueError("Duplicate order/product rows")
    if not frame["quantity"].str.fullmatch(r"[1-9][0-9]*").all():
        raise ValueError("Quantity must be a positive whole number")
    frame["quantity"] = frame["quantity"].astype("int64")
    dates = pd.to_datetime(frame["order_date_ist"], utc=True, format="mixed", errors="raise")
    frame["sales_date"] = dates.dt.tz_convert("Asia/Kolkata").dt.strftime("%Y-%m-%d")
    for field in ["unit_price_inr", "unit_cost_inr", "revenue_inr", "gross_profit_inr"]:
        frame[field.replace("_inr", "_paise")] = frame[field].map(cents)
    if (frame["unit_price_paise"] < 0).any() or (frame["unit_cost_paise"] < 0).any():
        raise ValueError("Prices cannot be negative")
    calculated_revenue = frame["unit_price_paise"] * frame["quantity"]
    calculated_profit = (frame["unit_price_paise"] - frame["unit_cost_paise"]) * frame["quantity"]
    if not (calculated_revenue == frame["revenue_paise"]).all() or not (calculated_profit == frame["gross_profit_paise"]).all():
        raise ValueError("Line revenue or gross profit does not reconcile with price and quantity")
    frame["recognized_revenue_paise"] = frame["revenue_paise"].where(frame["status"].eq("completed"), 0)
    frame["recognized_profit_paise"] = frame["gross_profit_paise"].where(frame["status"].eq("completed"), 0)
    frame["units_sold"] = frame["quantity"].where(frame["status"].eq("completed"), 0)
    completed = frame[frame["status"].eq("completed")].copy()
    order_count = completed["order_id"].nunique()
    revenue = completed["revenue_paise"].sum()
    profit = completed["gross_profit_paise"].sum()
    kpis = pd.DataFrame([{
        "revenue_inr": rupees(revenue), "gross_profit_inr": rupees(profit),
        "gross_margin_pct": round(100 * profit / revenue, 2) if revenue else None,
        "completed_orders": order_count, "cancelled_orders": frame.loc[frame["status"].eq("cancelled"), "order_id"].nunique(),
        "average_order_value_inr": round(rupees(revenue) / order_count, 2) if order_count else 0,
        "units_sold": completed["quantity"].sum(), "unique_customers": completed["customer_id"].nunique(),
    }])
    daily = completed.groupby("sales_date", as_index=False).agg(
        revenue_paise=("revenue_paise", "sum"), gross_profit_paise=("gross_profit_paise", "sum"),
        orders=("order_id", "nunique"), units=("quantity", "sum"),
    )
    top = completed.groupby(["product_id", "sku", "product_name"], as_index=False).agg(
        revenue_paise=("revenue_paise", "sum"), gross_profit_paise=("gross_profit_paise", "sum"),
        units=("quantity", "sum"),
    ).sort_values("revenue_paise", ascending=False)
    for summary in (daily, top):
        summary["revenue_inr"] = summary.pop("revenue_paise").map(rupees)
        summary["gross_profit_inr"] = summary.pop("gross_profit_paise").map(rupees)
    assert int(completed["revenue_paise"].sum()) == int(revenue)
    assert abs(daily["revenue_inr"].sum() - rupees(revenue)) < 0.005
    assert abs(top["revenue_inr"].sum() - rupees(revenue)) < 0.005
    frame["recognized_revenue_inr"] = frame["recognized_revenue_paise"].map(rupees)
    frame["recognized_profit_inr"] = frame["recognized_profit_paise"].map(rupees)
    output.mkdir(parents=True, exist_ok=True)
    cols = list(sorted(REQUIRED)) + ["status", "sales_date", "recognized_revenue_inr", "recognized_profit_inr", "units_sold"]
    frame[cols].to_csv(output / "powerbi_sales.csv", index=False)
    daily.to_csv(output / "daily_sales.csv", index=False)
    top.to_csv(output / "top_products.csv", index=False)
    kpis.to_csv(output / "kpis.csv", index=False)
    print(kpis.to_string(index=False))
    print(f"Reports saved in: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "output")
    args = parser.parse_args()
    analyze(args.source, args.output)

