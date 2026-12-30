from django.db.models import F
from django.db.models.deletion import ProtectedError
from rest_framework import filters, mixins, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Customer, Order, Product
from .serializers import CustomerSerializer, OrderCreateSerializer, OrderSerializer, ProductSerializer
from .services import cancel_order
from .permissions import InventoryPermission, CustomerPermission, OrderPermission


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    """A small endpoint to check that the backend is reachable."""
    return Response({"status": "ok", "service": "BizPulse"})


class ProductViewSet(viewsets.ModelViewSet):
    """List, create, retrieve, update and delete inventory products."""

    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    # Owner can modify inventory; staff can read it.
    permission_classes = [InventoryPermission]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["sku", "name", "category"]
    ordering_fields = ["name", "stock_quantity", "selling_price", "created_at"]

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response({"detail": "This product has order history and cannot be deleted."}, status=409)

    def get_queryset(self):
        products = super().get_queryset()
        status = self.request.query_params.get("stock_status")
        if status == "out_of_stock":
            return products.filter(stock_quantity=0)
        if status == "low_stock":
            return products.filter(stock_quantity__gt=0, stock_quantity__lte=F("reorder_level"))
        if status == "in_stock":
            return products.filter(stock_quantity__gt=0).filter(stock_quantity__gt=F("reorder_level"))
        return products



class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [CustomerPermission]
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "email", "phone"]

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response({"detail": "This customer has order history and cannot be deleted."}, status=409)


class OrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    queryset = Order.objects.select_related("customer").prefetch_related("items")
    serializer_class = OrderSerializer
    permission_classes = [OrderPermission]
    filter_backends = [filters.SearchFilter]
    search_fields = ["customer_name", "items__product_name", "items__product_sku"]

    def create(self, request, *args, **kwargs):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        return Response(OrderSerializer(order).data, status=201)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        order = cancel_order(self.get_object())
        return Response(OrderSerializer(order).data)



