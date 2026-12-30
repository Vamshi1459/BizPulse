from decimal import Decimal

from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import Order, OrderItem, Product


@transaction.atomic
def create_order(customer, items):
    """Save prices and reduce all stock together, or roll back the entire order."""
    ids = [item["product"].pk for item in items]
    products = {product.pk: product for product in Product.objects.select_for_update().filter(pk__in=ids).order_by("pk")}
    order = Order.objects.create(customer=customer, customer_name=customer.name)
    total = Decimal("0.00")
    for item in items:
        product = products.get(item["product"].pk)
        quantity = item["quantity"]
        if product is None:
            raise ValidationError({"items": "A selected product no longer exists."})
        changed = Product.objects.filter(pk=product.pk, stock_quantity__gte=quantity).update(
            stock_quantity=F("stock_quantity") - quantity,
            updated_at=timezone.now(),
        )
        if not changed:
            raise ValidationError({"items": f"Not enough stock for {product.name}."})
        OrderItem.objects.create(
            order=order, product=product, product_name=product.name,
            product_sku=product.sku, quantity=quantity,
            unit_price=product.selling_price, unit_cost=product.cost_price,
        )
        total += product.selling_price * quantity
    order.total = total
    order.save(update_fields=["total"])
    return order


@transaction.atomic
def cancel_order(order):
    """Cancel once, retain history, and restore all quantities."""
    changed = Order.objects.filter(pk=order.pk, status=Order.Status.COMPLETED).update(
        status=Order.Status.CANCELLED, cancelled_at=timezone.now()
    )
    if not changed:
        raise ValidationError({"detail": "This order has already been cancelled."})
    for item in order.items.order_by("product_id"):
        Product.objects.filter(pk=item.product_id).update(
            stock_quantity=F("stock_quantity") + item.quantity,
            updated_at=timezone.now(),
        )
    order.refresh_from_db()
    return order

