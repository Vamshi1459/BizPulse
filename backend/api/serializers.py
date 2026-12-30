from rest_framework import serializers

from .models import Customer, Order, OrderItem, Product
from .services import create_order


class ProductSerializer(serializers.ModelSerializer):
    sku = serializers.CharField(max_length=40)
    stock_status = serializers.CharField(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id", "sku", "name", "category", "cost_price", "selling_price",
            "stock_quantity", "reorder_level", "stock_status",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "stock_status", "created_at", "updated_at"]

    def validate_sku(self, value):
        normalized = value.strip().upper()
        existing = Product.objects.filter(sku__iexact=normalized)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError("A product with this SKU already exists.")
        return normalized



class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ["id", "name", "email", "phone", "created_at"]
        read_only_fields = ["id", "created_at"]


class OrderItemSerializer(serializers.ModelSerializer):
    line_total = serializers.DecimalField(max_digits=24, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "product", "product_name", "product_sku", "quantity", "unit_price", "unit_cost", "line_total"]
        read_only_fields = fields


class OrderSerializer(serializers.ModelSerializer):
    number = serializers.CharField(read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ["id", "number", "customer", "customer_name", "status", "total", "created_at", "cancelled_at", "items"]
        read_only_fields = fields


class OrderLineInputSerializer(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())
    quantity = serializers.IntegerField(min_value=1, max_value=1000000)


class OrderCreateSerializer(serializers.Serializer):
    customer = serializers.PrimaryKeyRelatedField(queryset=Customer.objects.all())
    items = OrderLineInputSerializer(many=True, allow_empty=False, max_length=50)

    def validate_items(self, items):
        ids = [item["product"].pk for item in items]
        if len(ids) != len(set(ids)):
            raise serializers.ValidationError("Each product can appear only once in an order.")
        return items

    def create(self, validated_data):
        return create_order(validated_data["customer"], validated_data["items"])


