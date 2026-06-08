from rest_framework import serializers

from .models import Order, OrderItem, Product


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "description",
            "price",
            "stock",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    total_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product",
            "product_name",
            "quantity",
            "unit_price",
            "total_price",
        ]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source="customer.username", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    assigned_staff_name = serializers.CharField(
        source="assigned_staff.username", read_only=True, allow_null=True
    )

    class Meta:
        model = Order
        fields = [
            "id",
            "customer",
            "customer_name",
            "status",
            "status_display",
            "total_amount",
            "shipping_address",
            "items",
            "assigned_staff",
            "assigned_staff_name",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "customer",
            "total_amount",
            "created_at",
            "updated_at",
        ]


class OrderCreateSerializer(serializers.Serializer):
    items = serializers.ListField(child=serializers.DictField(), min_length=1)
    shipping_address = serializers.CharField()

    def validate_items(self, value):
        for item in value:
            if "product_id" not in item or "quantity" not in item:
                raise serializers.ValidationError(
                    "Each item must have product_id and quantity"
                )
            if item["quantity"] < 1:
                raise serializers.ValidationError("Quantity must be at least 1")
        return value
