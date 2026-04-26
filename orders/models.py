import uuid
from django.db import models
from django.utils import timezone


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING   = "pending",   "Aguardando pagamento"
        PAID      = "paid",      "Pago"
        CANCELLED = "cancelled", "Cancelado"
        EXPIRED   = "expired",   "Expirado"

    # Identificação
    order_number = models.CharField(
        max_length=20, unique=True, db_index=True, editable=False
    )

    # Cliente — armazenamos apenas o necessário para entrega
    customer_email = models.EmailField(db_index=True)
    customer_name  = models.CharField(max_length=150, blank=True)
    # google_id: nunca exposto em endpoints públicos
    google_id      = models.CharField(max_length=100, blank=True)
    google_picture = models.URLField(max_length=500, blank=True)

    # Pagamento
    status      = models.CharField(max_length=20, choices=Status, default=Status.PENDING)
    total       = models.DecimalField(max_digits=10, decimal_places=2)
    pix_payload = models.TextField(blank=True)

    # Timestamps
    created_at  = models.DateTimeField(auto_now_add=True)
    paid_at     = models.DateTimeField(null=True, blank=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
        ]

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = self._generate_order_number()
        super().save(*args, **kwargs)

    @staticmethod
    def _generate_order_number() -> str:
        """Gera número de pedido único: JTEC-XXXXXXXX (hex aleatório)."""
        return f"JTEC-{uuid.uuid4().hex[:8].upper()}"

    def mark_paid(self):
        self.status = self.Status.PAID
        self.paid_at = timezone.now()
        self.save(update_fields=["status", "paid_at", "updated_at"])

    def __str__(self):
        return f"{self.order_number} — {self.customer_email} — {self.get_status_display()}"


class OrderItem(models.Model):
    order        = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product_id   = models.CharField(max_length=100)
    product_name = models.CharField(max_length=255)
    price        = models.DecimalField(max_digits=10, decimal_places=2)
    quantity     = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.product_name} x{self.quantity} — {self.order.order_number}"
