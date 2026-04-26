from rest_framework import serializers
from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    discount_percent = serializers.ReadOnlyField()

    class Meta:
        model  = Product
        fields = [
            "slug", "name", "description", "brand", "category",
            "price", "original_price", "discount_percent",
            "rating", "reviews", "sales", "stock",
            "gradient", "features", "badges",
        ]


class ProductListSerializer(serializers.ModelSerializer):
    """Versão reduzida para listagem (sem description completa)."""
    discount_percent = serializers.ReadOnlyField()

    class Meta:
        model  = Product
        fields = [
            "slug", "name", "brand", "category",
            "price", "original_price", "discount_percent",
            "rating", "reviews", "sales", "stock",
            "gradient", "badges",
        ]
