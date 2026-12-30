from django.test import SimpleTestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import Customer, Order, OrderItem, Product


class HealthTests(SimpleTestCase):
    def test_health_endpoint(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "service": "BizPulse"})


class ProductTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(get_user_model().objects.create_superuser(username='test-owner', password='DemoTest!123456'))
        self.url = "/api/products/"
        self.data = {
            "sku": "test-001", "name": "Notebook", "category": "Stationery",
            "cost_price": "35.00", "selling_price": "50.00",
            "stock_quantity": 12, "reorder_level": 5,
        }

    def create_product(self):
        response = self.client.post(self.url, self.data, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return response.data

    def test_create_and_retrieve_product(self):
        created = self.create_product()
        self.assertEqual(created["sku"], "TEST-001")
        self.assertEqual(created["stock_status"], "in_stock")
        response = self.client.get(f'{self.url}{created["id"]}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "Notebook")
        self.assertEqual(Product.objects.count(), 1)

    def test_search_and_stock_filter(self):
        self.create_product()
        self.client.post(self.url, {**self.data, "sku": "TEST-002", "name": "Pen", "stock_quantity": 2}, format="json")
        self.assertEqual(len(self.client.get(self.url, {"search": "note"}).data), 1)
        filtered = self.client.get(self.url, {"stock_status": "low_stock"}).data
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["name"], "Pen")

    def test_stock_update(self):
        product = self.create_product()
        response = self.client.patch(f'{self.url}{product["id"]}/', {"stock_quantity": 0}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["stock_status"], "out_of_stock")

    def test_rejects_invalid_and_duplicate_values(self):
        self.create_product()
        duplicate = self.client.post(self.url, {**self.data, "sku": "TEST-001"}, format="json")
        self.assertEqual(duplicate.status_code, 400)
        invalid = self.client.post(self.url, {**self.data, "sku": "NEW", "stock_quantity": -1, "cost_price": "-2.00"}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("stock_quantity", invalid.data)
        self.assertIn("cost_price", invalid.data)

    def test_delete_product(self):
        product = self.create_product()
        response = self.client.delete(f'{self.url}{product["id"]}/')
        self.assertEqual(response.status_code, 204)
        self.assertEqual(Product.objects.count(), 0)



class CustomerAndOrderTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(get_user_model().objects.create_superuser(username='test-owner', password='DemoTest!123456'))
        self.customer = Customer.objects.create(name="Example Customer")
        self.product = Product.objects.create(
            sku="ORD-1", name="Notebook", category="Stationery",
            cost_price="35.00", selling_price="50.00", stock_quantity=3, reorder_level=2
        )
        self.url = "/api/orders/"

    def order_data(self, quantity=2):
        return {"customer": self.customer.pk, "items": [{"product": self.product.pk, "quantity": quantity}]}

    def test_customer_crud(self):
        response = self.client.post("/api/customers/", {"name": "Demo", "email": "demo@example.com", "phone": ""}, format="json")
        self.assertEqual(response.status_code, 201)
        customer_id = response.data["id"]
        self.assertEqual(self.client.get("/api/customers/?search=Demo").data[0]["id"], customer_id)
        response = self.client.patch(f"/api/customers/{customer_id}/", {"name": "Demo Updated"}, format="json")
        self.assertEqual(response.data["name"], "Demo Updated")
        self.assertEqual(self.client.delete(f"/api/customers/{customer_id}/").status_code, 204)

    def test_orders_deduct_stock_and_calculate_price(self):
        response = self.client.post(self.url, self.order_data(), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["total"], "100.00")
        self.assertEqual(response.data["items"][0]["unit_price"], "50.00")
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 1)
        self.assertEqual(self.product.stock_status, "low_stock")

    def test_oversell_is_rejected(self):
        response = self.client.post(self.url, self.order_data(4), format="json")
        self.assertEqual(response.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)
        self.assertEqual(Order.objects.count(), 0)

    def test_order_transaction_rolls_back_if_second_line_fails(self):
        another = Product.objects.create(sku="ORD-2", name="Pen", category="Stationery", cost_price=5, selling_price=10, stock_quantity=0)
        response = self.client.post(self.url, {"customer": self.customer.pk, "items": [
            {"product": self.product.pk, "quantity": 1}, {"product": another.pk, "quantity": 1}
        ]}, format="json")
        self.assertEqual(response.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)
        self.assertEqual(Order.objects.count(), 0)

    def test_duplicate_items_and_zero_quantity_rejected(self):
        data = self.order_data()
        data["items"].append(data["items"][0])
        self.assertEqual(self.client.post(self.url, data, format="json").status_code, 400)
        self.assertEqual(self.client.post(self.url, self.order_data(0), format="json").status_code, 400)

    def test_cancel_restores_stock_only_once(self):
        order = self.client.post(self.url, self.order_data(), format="json").data
        cancel_url = f'{self.url}{order["id"]}/cancel/'
        self.assertEqual(self.client.post(cancel_url).data["status"], "cancelled")
        self.assertEqual(self.client.post(cancel_url).status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)

    def test_protect_order_history_and_preserve_historical_price(self):
        order = self.client.post(self.url, self.order_data(), format="json").data
        self.assertEqual(self.client.patch(f"/api/products/{self.product.pk}/", {"selling_price": "90.00"}, format="json").status_code, 200)
        self.assertEqual(self.client.get(f'{self.url}{order["id"]}/').data["total"], "100.00")
        self.assertEqual(self.client.delete(f"/api/products/{self.product.pk}/").status_code, 409)
        self.assertEqual(self.client.delete(f"/api/customers/{self.customer.pk}/").status_code, 409)
        self.assertEqual(self.client.delete(f'{self.url}{order["id"]}/').status_code, 405)



