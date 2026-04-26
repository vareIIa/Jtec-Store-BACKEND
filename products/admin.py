from django.contrib import admin
from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display  = ["slug", "brand", "name", "category", "price", "sales", "is_active"]
    list_filter   = ["category", "is_active", "brand"]
    search_fields = ["name", "brand", "slug"]
    list_editable = ["is_active"]
    prepopulated_fields = {"slug": ("name",)}
    ordering = ["-sales"]
    fieldsets = (
        ("Produto", {"fields": ("slug", "name", "brand", "category", "description", "is_active")}),
        ("Preços", {"fields": ("price", "original_price")}),
        ("Métricas", {"fields": ("rating", "reviews", "sales", "stock")}),
        ("Visual", {"fields": ("gradient", "features", "badges")}),
    )
