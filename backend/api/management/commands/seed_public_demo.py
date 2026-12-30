from datetime import timedelta
from random import Random

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from api.models import Customer, Order, Product
from api.services import cancel_order, create_order


class Command(BaseCommand):
    help = "Seed an empty, dedicated public demo database with fictional business records."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.PUBLIC_DEMO:
            raise CommandError("Seed is restricted to PUBLIC_DEMO mode.")
        if (get_user_model().objects.exists()
                or Product.objects.exclude(sku__startswith="DEMO-").exists()
                or Customer.objects.exclude(name__startswith="Demo Customer ").exists()
                or Customer.objects.exclude(email="").exists()
                or Customer.objects.exclude(phone="").exists()):
            raise CommandError("Refusing to expose a database containing non-demo records or user accounts.")
        if Product.objects.exists() or Customer.objects.exists() or Order.objects.exists():
            self.stdout.write("Database already contains data; nothing changed.")
            return

        catalog = [
            ("DEMO-PEN", "Gel Pen", "Stationery", 12, 25),
            ("DEMO-NBK", "Notebook", "Stationery", 35, 65),
            ("DEMO-BAG", "Laptop Bag", "Accessories", 650, 1099),
            ("DEMO-MSE", "Wireless Mouse", "Electronics", 450, 799),
            ("DEMO-MAT", "Desk Mat", "Accessories", 250, 499),
            ("DEMO-ORG", "Desk Organizer", "Accessories", 150, 349),
            ("DEMO-BOT", "Water Bottle", "Lifestyle", 180, 299),
            ("DEMO-USB", "USB Cable", "Electronics", 120, 249),
        ]
        products = [
            Product.objects.create(sku=sku, name=name, category=category,
                                   cost_price=cost, selling_price=price, stock_quantity=500, reorder_level=10)
            for sku, name, category, cost, price in catalog
        ]
        customers = [Customer.objects.create(name=f"Demo Customer {i:02d}") for i in range(1, 16)]
        rng = Random(42)
        now = timezone.now()
        for i in range(75):
            chosen = rng.sample(products, rng.randint(1, 3))
            order = create_order(rng.choice(customers), [
                {"product": product, "quantity": rng.randint(1, 5)} for product in chosen
            ])
            at = now - timedelta(days=rng.randrange(29), hours=rng.randrange(1, 23))
            if i % 11 == 0:
                cancel_order(order)
                Order.objects.filter(pk=order.pk).update(created_at=at, cancelled_at=at + timedelta(hours=1))
            else:
                Order.objects.filter(pk=order.pk).update(created_at=at)
        Product.objects.filter(pk=products[0].pk).update(stock_quantity=3)
        Product.objects.filter(pk=products[1].pk).update(stock_quantity=0)
        self.stdout.write(self.style.SUCCESS("Created 8 fictional products, 15 customers and 75 orders."))

