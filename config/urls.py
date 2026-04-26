from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView


def health_check(request):
    """Health check simples — sem informações sensíveis."""
    return JsonResponse({"status": "ok", "service": "jtec-store-api"})


urlpatterns = [
    # ── Admin ──────────────────────────────────────────────────────────────
    path("admin/", admin.site.urls),

    # ── Health ─────────────────────────────────────────────────────────────
    path("api/health/", health_check, name="health"),

    # ── Apps ───────────────────────────────────────────────────────────────
    path("api/orders/", include("orders.urls")),
    path("api/products/", include("products.urls")),

    # ── OpenAPI schema + Swagger UI + ReDoc ────────────────────────────────
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
]
