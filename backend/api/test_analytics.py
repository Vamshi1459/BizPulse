import csv
import io
from datetime import datetime, timezone

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APITestCase

from .models import Customer, Order, Product
from .permissions import STAFF_GROUP

User = get_user_model()


class AnalyticsTests(APITestCase):
    def setUp(self):
        owner = User.objects.create_superuser(username="analytics-owner", password="Tests!unique-1234")
        self.client.force_authenticate(owner)
        self.customer = Customer.objects.create(name="Demo Customer")
        self.product = Product.objects.create(sku="NB-001", name="Notebook", category="Stationery", cost_price="35.00", selling_price="50.00", stock_quantity=10, reorder_level=5)
        self.params = {"start": "2026-12-31", "end": "2026-12-31"}

    def sale(self, quantity, at, cancel=False):
        response = self.client.post("/api/orders/", {"customer": self.customer.pk, "items": [{"product": self.product.pk, "quantity": quantity}]}, format="json")
        self.assertEqual(response.status_code, 201)
        order_id = response.data["id"]
        Order.objects.filter(pk=order_id).update(created_at=at)
        if cancel:
            self.client.post(f"/api/orders/{order_id}/cancel/")
        return order_id

    def test_kpis_timezone_and_cancelled_excluded(self):
        # 18:30 UTC on Dec 30 is midnight IST on Dec 31.
        self.sale(2, datetime(2026, 12, 30, 18, 30, tzinfo=timezone.utc))
        self.sale(1, datetime(2026, 12, 31, 9, tzinfo=timezone.utc), cancel=True)
        self.sale(1, datetime(2026, 12, 30, 18, 29, tzinfo=timezone.utc))
        response = self.client.get("/api/analytics/", self.params)
        self.assertEqual(response.status_code, 200, response.data)
        data = response.data
        self.assertEqual(data["kpis"]["revenue"], "100.00")
        self.assertEqual(data["kpis"]["gross_profit"], "30.00")
        self.assertEqual(data["kpis"]["gross_margin_percent"], "30.00")
        self.assertEqual(data["kpis"]["average_order_value"], "100.00")
        self.assertEqual(data["kpis"]["completed_orders"], 1)
        self.assertEqual(data["kpis"]["cancelled_orders"], 1)
        self.assertEqual(data["kpis"]["units_sold"], 2)
        self.assertEqual(data["daily"][0]["revenue"], "100.00")
        self.assertEqual(data["top_products"][0]["units"], 2)

    def test_empty_data_and_invalid_range(self):
        response = self.client.get("/api/analytics/", {"start": "2026-12-30", "end": "2026-12-31"})
        self.assertEqual(response.data["kpis"]["revenue"], "0.00")
        self.assertIsNone(response.data["kpis"]["gross_margin_percent"])
        self.assertEqual(len(response.data["daily"]), 2)
        self.assertEqual(response.data["top_products"], [])
        self.assertEqual(self.client.get("/api/analytics/", {"start": "2027-01-01", "end": "2026-12-31"}).status_code, 400)

    def test_csv_matches_completed_sales_and_escapes_formula(self):
        self.product.name = "=Demo"
        self.product.save()
        self.sale(2, datetime(2026, 12, 31, 4, tzinfo=timezone.utc))
        self.sale(1, datetime(2026, 12, 31, 5, tzinfo=timezone.utc), cancel=True)
        response = self.client.get("/api/analytics/export/", self.params)
        self.assertEqual(response.status_code, 200)
        rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["revenue_inr"], "100.00")
        self.assertEqual(rows[0]["gross_profit_inr"], "30.00")
        self.assertEqual(rows[0]["product_name"], "'=Demo")
        self.assertNotIn("customer_name", rows[0])

    def test_staff_and_anonymous_cannot_download_financial_reports(self):
        staff = User.objects.create_user(username="report-staff", password="Tests!unique-9876")
        staff.groups.add(Group.objects.create(name=STAFF_GROUP))
        self.client.force_authenticate(staff)
        self.assertEqual(self.client.get("/api/analytics/").status_code, 403)
        self.assertEqual(self.client.get("/api/analytics/export/").status_code, 403)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/analytics/").status_code, 403)


    def test_audit_report_includes_cancelled_orders_without_revenue(self):
        self.sale(2, datetime(2026, 12, 31, 4, tzinfo=timezone.utc))
        self.sale(1, datetime(2026, 12, 31, 5, tzinfo=timezone.utc), cancel=True)
        response = self.client.get("/api/analytics/orders-export/", self.params)
        rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
        self.assertEqual(len(rows), 2)
        cancelled = next(row for row in rows if row["status"] == "cancelled")
        self.assertEqual(cancelled["original_total_inr"], "50.00")
        self.assertEqual(cancelled["recognized_revenue_inr"], "0.00")
