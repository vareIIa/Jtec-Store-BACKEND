from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal


class Product(models.Model):
    class Category(models.TextChoices):
        NOTEBOOKS     = "Notebooks",      "Notebooks"
        PROCESSADORES = "Processadores",  "Processadores"
        GPUS          = "Placas de Vídeo","Placas de Vídeo"
        MONITORES     = "Monitores",      "Monitores"
        PERIFERICOS   = "Periféricos",    "Periféricos"
        SMARTPHONES   = "Smartphones",    "Smartphones"
        ARMAZENAMENTO = "Armazenamento",  "Armazenamento"
        RAM           = "Memória RAM",    "Memória RAM"

    # Identificação
    slug        = models.SlugField(max_length=100, unique=True, db_index=True)
    name        = models.CharField(max_length=255)
    description = models.TextField()
    brand       = models.CharField(max_length=100)
    category    = models.CharField(max_length=50, choices=Category, db_index=True)

    # Preços
    price          = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    original_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    # Avaliação
    rating  = models.DecimalField(
        max_digits=3, decimal_places=1,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("5"))],
        default=Decimal("5.0"),
    )
    reviews = models.PositiveIntegerField(default=0)
    sales   = models.PositiveIntegerField(default=0)

    # Estoque
    stock = models.PositiveIntegerField(null=True, blank=True, help_text="None = estoque não monitorado")

    # Flags
    is_active  = models.BooleanField(default=True)
    gradient   = models.CharField(max_length=200, default="from-indigo-600 to-violet-600")
    features   = models.JSONField(default=list, blank=True)
    badges     = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-sales", "name"]
        indexes  = [models.Index(fields=["category", "is_active"])]

    def __str__(self):
        return f"{self.brand} — {self.name}"

    @property
    def discount_percent(self):
        if self.original_price and self.original_price > self.price:
            return round((1 - self.price / self.original_price) * 100)
        return None
