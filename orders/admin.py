from django.contrib import admin
from django.utils.html import format_html
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model  = OrderItem
    extra  = 0
    fields = ["product_id", "product_name", "price", "quantity"]
    readonly_fields = ["product_id", "product_name", "price", "quantity"]
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display  = ["order_number", "customer_email", "total_brl", "status_badge", "created_at"]
    list_filter   = ["status", "created_at"]
    search_fields = ["order_number", "customer_email", "customer_name"]
    readonly_fields = [
        "order_number", "customer_email", "customer_name",
        "total", "pix_payload", "created_at", "updated_at", "paid_at",
    ]
    # google_id e google_picture ficam ocultos na listagem por privacidade
    exclude = []
    inlines = [OrderItemInline]
    ordering = ["-created_at"]

    fieldsets = (
        ("Pedido", {
            "fields": ("order_number", "status", "total", "paid_at"),
        }),
        ("Cliente", {
            "fields": ("customer_email", "customer_name"),
        }),
        ("PIX", {
            "classes": ("collapse",),
            "fields": ("pix_payload",),
        }),
        ("Metadados", {
            "classes": ("collapse",),
            "fields": ("created_at", "updated_at"),
        }),
    )

    def total_brl(self, obj):
        return f"R$ {obj.total:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    total_brl.short_description = "Total"

    def status_badge(self, obj):
        colors = {
            "pending":   "#f59e0b",
            "paid":      "#10b981",
            "cancelled": "#ef4444",
            "expired":   "#6b7280",
        }
        color = colors.get(obj.status, "#6b7280")
        return format_html(
            '<span style="color:{}; font-weight:bold">{}</span>',
            color,
            obj.get_status_display(),
        )
    status_badge.short_description = "Status"
