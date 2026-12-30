from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .auth_views import login_view, logout_view, session_view
from .team import StaffViewSet
from .analytics import analytics_summary, sales_csv, orders_audit_csv

from .views import health, ProductViewSet, CustomerViewSet, OrderViewSet

router = DefaultRouter()
router.register("products", ProductViewSet, basename="product")
router.register("customers", CustomerViewSet, basename="customer")
router.register("orders", OrderViewSet, basename="order")
router.register("team", StaffViewSet, basename="team")

urlpatterns = [
    path("health/", health, name="health"),
    path("analytics/", analytics_summary),
    path("analytics/export/", sales_csv),
    path("analytics/orders-export/", orders_audit_csv),
    path("auth/session/", session_view),
    path("auth/login/", login_view),
    path("auth/logout/", logout_view),
    path("", include(router.urls)),
]





