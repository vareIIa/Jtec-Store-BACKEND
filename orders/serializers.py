from decimal import Decimal
from rest_framework import serializers
from .models import Order, OrderItem


# ─── Input ────────────────────────────────────────────────────────────────────

class CustomerSerializer(serializers.Serializer):
    email          = serializers.EmailField()
    name           = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    google_id      = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    google_picture = serializers.URLField(max_length=500, required=False, allow_blank=True, default="")

    def validate_email(self, value: str) -> str:
        return value.lower().strip()


class OrderItemInputSerializer(serializers.Serializer):
    product_id   = serializers.CharField(max_length=100)
    product_name = serializers.CharField(max_length=255)
    price        = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))

    def validate_product_id(self, value: str) -> str:
        # Apenas alfanumérico, hífens e underscores
        import re
        if not re.match(r"^[a-zA-Z0-9_-]{1,100}$", value):
            raise serializers.ValidationError("product_id inválido.")
        return value


class CreateOrderSerializer(serializers.Serializer):
    customer = CustomerSerializer()
    items    = OrderItemInputSerializer(many=True, min_length=1, max_length=50)

    def validate_items(self, items):
        total = sum(item["price"] for item in items)
        if total > Decimal("99999.99"):
            raise serializers.ValidationError("Valor total do pedido excede o limite permitido.")
        return items


# ─── Output ───────────────────────────────────────────────────────────────────

class OrderItemOutputSerializer(serializers.ModelSerializer):
    class Meta:
        model  = OrderItem
        fields = ["product_id", "product_name", "price"]


class OrderResponseSerializer(serializers.ModelSerializer):
    items = OrderItemOutputSerializer(many=True, read_only=True)

    class Meta:
        model  = Order
        fields = [
            "order_number",
            "pix_payload",
            "total",
            "customer_email",
            "customer_name",
            "items",
        ]
        # google_id e google_picture nunca são expostos
