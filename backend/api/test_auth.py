from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client
from rest_framework.test import APITestCase

from .models import Product, Customer
from .permissions import STAFF_GROUP

User = get_user_model()


class AuthTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser(username="owner-test", password="Test!owner-example-123")
        self.staff = User.objects.create_user(username="staff-test", password="Test!staff-example-456")
        self.staff.groups.add(Group.objects.create(name=STAFF_GROUP))
        self.product = Product.objects.create(sku="AUTH1", name="Pen", category="Stationery", cost_price=5, selling_price=10, stock_quantity=10)
        self.customer = Customer.objects.create(name="Demo")

    def test_anonymous_business_data_protected(self):
        for endpoint in ["products", "customers", "orders", "team"]:
            self.assertIn(self.client.get(f"/api/{endpoint}/").status_code, (401, 403))
        self.assertEqual(self.client.get("/api/health/").status_code, 200)
        self.assertIsNone(self.client.get("/api/auth/session/").data["user"] if hasattr(self.client.get("/api/auth/session/"), "data") else self.client.get("/api/auth/session/").json()["user"])

    def test_staff_permissions(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.get("/api/products/").status_code, 200)
        self.assertEqual(self.client.patch(f"/api/products/{self.product.pk}/", {"stock_quantity": 0}, format="json").status_code, 403)
        self.assertEqual(self.client.post("/api/customers/", {"name": "Another Demo"}, format="json").status_code, 201)
        self.assertEqual(self.client.delete(f"/api/customers/{self.customer.pk}/").status_code, 403)
        order = self.client.post("/api/orders/", {"customer": self.customer.pk, "items": [{"product": self.product.pk, "quantity": 1}]}, format="json")
        self.assertEqual(order.status_code, 201)
        self.assertEqual(self.client.post(f'/api/orders/{order.data["id"]}/cancel/').status_code, 403)
        self.assertEqual(self.client.get("/api/team/").status_code, 403)

    def test_owner_can_manage_team_and_password_is_not_returned(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/team/", {"username": "demo-worker", "password": "Unique!DemoWorker#2026"}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertNotIn("password", response.data)
        user = User.objects.get(username="demo-worker")
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.check_password("Unique!DemoWorker#2026"))
        self.assertTrue(user.groups.filter(name=STAFF_GROUP).exists())
        self.assertEqual(self.client.post(f"/api/team/{user.pk}/deactivate/").status_code, 200)
        user.refresh_from_db()
        self.assertFalse(user.is_active)

    def test_login_session_csrf_and_logout(self):
        client = Client(enforce_csrf_checks=True)
        response = client.get("/api/auth/session/")
        token = response.cookies["csrftoken"].value
        payload = {"username": "owner-test", "password": "Test!owner-example-123"}
        self.assertEqual(client.post("/api/auth/login/", payload, content_type="application/json").status_code, 403)
        response = client.post("/api/auth/login/", payload, content_type="application/json", HTTP_X_CSRFTOKEN=token, HTTP_ORIGIN="http://localhost:5173")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["user"]["role"], "owner")
        self.assertEqual(client.get("/api/products/").status_code, 200)
        self.assertEqual(client.patch(f"/api/products/{self.product.pk}/", {"stock_quantity": 8}, content_type="application/json").status_code, 403)
        new_token = client.cookies["csrftoken"].value
        self.assertEqual(client.patch(f"/api/products/{self.product.pk}/", {"stock_quantity": 8}, content_type="application/json", HTTP_X_CSRFTOKEN=new_token, HTTP_ORIGIN="http://localhost:5173").status_code, 200)
        self.assertEqual(client.post("/api/auth/logout/", HTTP_X_CSRFTOKEN=new_token).status_code, 200)
        self.assertIn(client.get("/api/products/").status_code, (401, 403))

    def test_invalid_login_and_nonmember_read_rejected(self):
        response = self.client.post("/api/auth/login/", {"username": "owner-test", "password": "wrong"}, format="json")
        self.assertEqual(response.status_code, 403)
        outsider = User.objects.create_user(username="outsider", password="Demo!password123")
        self.client.force_authenticate(outsider)
        self.assertEqual(self.client.get("/api/customers/").status_code, 403)

