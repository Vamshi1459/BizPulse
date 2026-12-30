from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from rest_framework.test import APITestCase

from .models import Customer, Order, Product


class PublicDemoTests(APITestCase):
    def test_seed_refuses_normal_database(self):
        with self.assertRaises(CommandError):
            call_command("seed_public_demo")
        self.assertEqual(Product.objects.count(), 0)

    @override_settings(PUBLIC_DEMO=True)
    def test_read_only_demo_and_idempotent_seed(self):
        call_command("seed_public_demo")
        call_command("seed_public_demo")
        self.assertEqual(Product.objects.count(), 8)
        self.assertEqual(Customer.objects.count(), 15)
        self.assertEqual(Order.objects.count(), 75)
        self.assertEqual(get_user_model().objects.count(), 0)
        self.assertEqual(self.client.get("/api/auth/session/").json()["user"]["role"], "demo")
        for url in ("products/", "customers/", "orders/", "analytics/", "analytics/export/"):
            self.assertEqual(self.client.get("/api/" + url).status_code, 200, url)
        for url in ("products/", "customers/", "orders/", "team/"):
            self.assertIn(self.client.post("/api/" + url, {}, format="json").status_code, (401, 403), url)
        self.assertIn(self.client.get("/api/team/").status_code, (401, 403))
        first = Product.objects.first()
        self.assertIn(self.client.patch(f"/api/products/{first.pk}/", {"stock_quantity": 1}, format="json").status_code, (401, 403))
        self.assertIn(self.client.delete(f"/api/customers/{Customer.objects.first().pk}/").status_code, (401, 403))
        self.assertIn(self.client.post(f"/api/orders/{Order.objects.first().pk}/cancel/").status_code, (401, 403))

    @override_settings(PUBLIC_DEMO=True)
    def test_seed_rejects_non_demo_records(self):
        Customer.objects.create(name="Not a synthetic customer")
        with self.assertRaises(CommandError):
            call_command("seed_public_demo")

