import csv
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Max, Sum
from django.conf import settings
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import Order, OrderItem, Product
from .permissions import AnalyticsPermission

REPORT_TZ = ZoneInfo("Asia/Kolkata")
ZERO = Decimal("0.00")


def money(value):
    return format((value or ZERO).quantize(Decimal("0.01")), "f")


def amount(price_field, quantity_field):
    return ExpressionWrapper(
        F(price_field) * F(quantity_field),
        output_field=DecimalField(max_digits=24, decimal_places=2),
    )


def date_range(request):
    today = timezone.now().astimezone(REPORT_TZ).date()
    if settings.PUBLIC_DEMO:
        latest = Order.objects.aggregate(latest=Max("created_at"))["latest"]
        if latest:
            today = latest.astimezone(REPORT_TZ).date()
    try:
        start = date.fromisoformat(request.query_params.get("start", (today - timedelta(days=29)).isoformat()))
        end = date.fromisoformat(request.query_params.get("end", today.isoformat()))
        if end < start or (end - start).days > 365:
            raise ValueError
        lower = datetime.combine(start, time.min, tzinfo=REPORT_TZ)
        upper = datetime.combine(end + timedelta(days=1), time.min, tzinfo=REPORT_TZ)
    except (ValueError, OverflowError):
        raise ValidationError({"date_range": "Choose valid dates in order, with a maximum of 366 days."})
    return start, end, lower, upper


def completed_orders(lower, upper):
    return Order.objects.filter(created_at__gte=lower, created_at__lt=upper, status=Order.Status.COMPLETED)


@api_view(["GET"])
@permission_classes([AnalyticsPermission])
def analytics_summary(request):
    start, end, lower, upper = date_range(request)
    completed = completed_orders(lower, upper)
    lines = OrderItem.objects.filter(order__in=completed)
    order_stats = completed.aggregate(revenue=Sum("total"), orders=Count("id"), customers=Count("customer", distinct=True))
    line_stats = lines.aggregate(cost=Sum(amount("unit_cost", "quantity")), units=Sum("quantity"))
    revenue = order_stats["revenue"] or ZERO
    cost = line_stats["cost"] or ZERO
    gross_profit = revenue - cost
    order_count = order_stats["orders"]
    cancelled_count = Order.objects.filter(created_at__gte=lower, created_at__lt=upper, status=Order.Status.CANCELLED).count()

    by_day = completed.annotate(day=TruncDate("created_at", tzinfo=REPORT_TZ)).values("day").annotate(
        revenue=Sum("total"), orders=Count("id")
    ).order_by("day")
    daily_lookup = {row["day"]: row for row in by_day}
    daily = []
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        point = daily_lookup.get(day)
        daily.append({
            "date": day.isoformat(),
            "revenue": money(point["revenue"] if point else ZERO),
            "orders": point["orders"] if point else 0,
        })

    best_sellers = lines.values("product_id", "product_name", "product_sku").annotate(
        units=Sum("quantity"), revenue=Sum(amount("unit_price", "quantity"))
    ).order_by("-revenue", "-units", "product_id")[:10]
    top_products = [
        {**row, "revenue": money(row["revenue"])} for row in best_sellers
    ]

    inventory = Product.objects.aggregate(value=Sum(amount("cost_price", "stock_quantity")), units=Sum("stock_quantity"))
    low = Product.objects.filter(stock_quantity__gt=0, stock_quantity__lte=F("reorder_level")).count()
    out = Product.objects.filter(stock_quantity=0).count()

    return Response({
        "range": {"start": start.isoformat(), "end": end.isoformat(), "timezone": "Asia/Kolkata"},
        "kpis": {
            "revenue": money(revenue),
            "gross_profit": money(gross_profit),
            "gross_margin_percent": money((gross_profit / revenue * 100) if revenue else ZERO) if revenue else None,
            "average_order_value": money(revenue / order_count if order_count else ZERO),
            "completed_orders": order_count,
            "cancelled_orders": cancelled_count,
            "unique_customers": order_stats["customers"],
            "units_sold": line_stats["units"] or 0,
        },
        "daily": daily,
        "top_products": top_products,
        "inventory": {"cost_value": money(inventory["value"]), "units": inventory["units"] or 0, "low_stock": low, "out_of_stock": out},
    })


def safe_cell(value):
    """Prevent spreadsheet programs from interpreting data as a formula."""
    value = str(value)
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


@api_view(["GET"])
@permission_classes([AnalyticsPermission])
def sales_csv(request):
    start, end, lower, upper = date_range(request)
    entries = OrderItem.objects.select_related("order").filter(order__in=completed_orders(lower, upper)).order_by("order__created_at", "order_id", "id")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="bizpulse-sales-{start}-{end}.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["order_id", "order_number", "order_date_ist", "customer_id", "product_id", "sku", "product_name", "quantity", "unit_price_inr", "unit_cost_inr", "revenue_inr", "gross_profit_inr"])
    for line in entries.iterator():
        order = line.order
        revenue = line.unit_price * line.quantity
        profit = (line.unit_price - line.unit_cost) * line.quantity
        writer.writerow([
            order.pk, order.number, order.created_at.astimezone(REPORT_TZ).isoformat(),
            order.customer_id, line.product_id, safe_cell(line.product_sku), safe_cell(line.product_name), line.quantity,
            money(line.unit_price), money(line.unit_cost), money(revenue), money(profit)
        ])
    return response



@api_view(["GET"])
@permission_classes([AnalyticsPermission])
def orders_audit_csv(request):
    start, end, lower, upper = date_range(request)
    entries = Order.objects.filter(created_at__gte=lower, created_at__lt=upper).order_by("created_at", "id")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="bizpulse-all-orders-{start}-{end}.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["order_number", "customer_id", "created_at_ist", "status", "cancelled_at_ist", "original_total_inr", "recognized_revenue_inr"])
    for order in entries.iterator():
        writer.writerow([
            order.number, order.customer_id, order.created_at.astimezone(REPORT_TZ).isoformat(),
            order.status, order.cancelled_at.astimezone(REPORT_TZ).isoformat() if order.cancelled_at else "",
            money(order.total), money(order.total if order.status == Order.Status.COMPLETED else ZERO),
        ])
    return response

