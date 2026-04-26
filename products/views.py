from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Product
from .serializers import ProductSerializer, ProductListSerializer


class ProductListView(APIView):
    """
    GET /api/products/

    Lista produtos ativos com filtro opcional por categoria.
    """

    @extend_schema(
        tags=["products"],
        summary="Listar produtos",
        parameters=[
            OpenApiParameter(
                name="category",
                description="Filtra por categoria (ex: Notebooks, Processadores, Smartphones…)",
                required=False,
                type=str,
            ),
            OpenApiParameter(
                name="search",
                description="Busca por nome ou marca",
                required=False,
                type=str,
            ),
            OpenApiParameter(
                name="sort",
                description="Ordenação: popular | price_asc | price_desc | rating | new",
                required=False,
                type=str,
            ),
        ],
        responses={200: ProductListSerializer(many=True)},
    )
    def get(self, request):
        qs = Product.objects.filter(is_active=True)

        # Filtros
        category = request.query_params.get("category", "").strip()
        if category:
            qs = qs.filter(category=category)

        search = request.query_params.get("search", "").strip()
        if search:
            qs = qs.filter(name__icontains=search) | qs.filter(brand__icontains=search)

        # Ordenação
        sort = request.query_params.get("sort", "popular")
        order_map = {
            "popular":    "-sales",
            "price_asc":  "price",
            "price_desc": "-price",
            "rating":     "-rating",
            "new":        "-created_at",
        }
        qs = qs.order_by(order_map.get(sort, "-sales"))

        serializer = ProductListSerializer(qs, many=True)
        return Response(serializer.data)


class ProductDetailView(APIView):
    """
    GET /api/products/{slug}/

    Retorna detalhes completos de um produto.
    """

    @extend_schema(
        tags=["products"],
        summary="Detalhes do produto",
        responses={
            200: ProductSerializer,
            404: OpenApiResponse(description="Produto não encontrado"),
        },
    )
    def get(self, request, slug: str):
        try:
            product = Product.objects.get(slug=slug, is_active=True)
        except Product.DoesNotExist:
            return Response({"error": "Produto não encontrado."}, status=status.HTTP_404_NOT_FOUND)

        return Response(ProductSerializer(product).data)
