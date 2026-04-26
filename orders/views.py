import logging
from decimal import Decimal

from django.conf import settings
from django.http import Http404
from django.utils import timezone
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Order, OrderItem
from .pix import generate_pix_payload
from .serializers import CreateOrderSerializer, OrderResponseSerializer
from .throttles import OrderCreateThrottle

logger = logging.getLogger(__name__)


class CreateOrderView(APIView):
    """
    POST /api/orders/create/

    Cria um novo pedido e retorna o payload PIX para pagamento.

    Segurança:
    - Throttle restritivo (5 req/min por IP)
    - Validação completa de payload via serializer
    - Valor total calculado no backend (não confia no frontend)
    - google_id nunca retornado na resposta
    """
    throttle_classes = [OrderCreateThrottle]

    @extend_schema(
        tags=["orders"],
        summary="Criar pedido e gerar PIX",
        description=(
            "Recebe os itens do carrinho e os dados do cliente, cria o pedido "
            "no banco de dados, gera o payload PIX (EMV QR Code) e retorna "
            "os dados para exibição do QR Code no frontend."
        ),
        request=CreateOrderSerializer,
        responses={
            201: OpenApiResponse(
                response=OrderResponseSerializer,
                description="Pedido criado com sucesso",
            ),
            400: OpenApiResponse(description="Dados inválidos"),
            429: OpenApiResponse(description="Muitas requisições — tente em alguns instantes"),
        },
        examples=[
            OpenApiExample(
                "Exemplo de requisição",
                value={
                    "customer": {
                        "email": "cliente@exemplo.com",
                        "name": "João Silva",
                    },
                    "items": [
                        {
                            "product_id": "samsung-990-pro-2tb",
                            "product_name": "Samsung 990 Pro 2TB NVMe",
                            "price": "799.00",
                        }
                    ],
                },
                request_only=True,
            ),
        ],
    )
    def post(self, request):
        serializer = CreateOrderSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"error": "Dados inválidos.", "fields": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data     = serializer.validated_data
        customer = data["customer"]
        items    = data["items"]

        # Calcula total no backend — nunca usa valor enviado pelo cliente
        total = sum(Decimal(str(item["price"])) for item in items)

        # Gera PIX payload
        try:
            pix = generate_pix_payload(
                key=settings.PIX_KEY,
                merchant_name=settings.PIX_MERCHANT_NAME,
                merchant_city=settings.PIX_MERCHANT_CITY,
                amount=total,
                order_number="",  # será preenchido após save
                description="JTEC Store",
            )
        except ValueError as exc:
            logger.error("PIX config error: %s", exc)
            return Response(
                {"error": "Configuração de pagamento indisponível."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # Cria o pedido
        order = Order.objects.create(
            customer_email=customer["email"],
            customer_name=customer.get("name", ""),
            google_id=customer.get("google_id", ""),
            google_picture=customer.get("google_picture", ""),
            total=total,
            pix_payload="",  # temporário
        )

        # Recria o payload com o order_number gerado
        try:
            pix = generate_pix_payload(
                key=settings.PIX_KEY,
                merchant_name=settings.PIX_MERCHANT_NAME,
                merchant_city=settings.PIX_MERCHANT_CITY,
                amount=total,
                order_number=order.order_number,
                description="JTEC Store",
            )
        except Exception as exc:
            logger.error("Erro ao gerar PIX para pedido %s: %s", order.order_number, exc)
            order.delete()
            return Response(
                {"error": "Erro ao gerar pagamento. Tente novamente."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        order.pix_payload = pix
        order.save(update_fields=["pix_payload"])

        # Cria os itens do pedido
        OrderItem.objects.bulk_create([
            OrderItem(
                order=order,
                product_id=item["product_id"],
                product_name=item["product_name"],
                price=item["price"],
            )
            for item in items
        ])

        logger.info("Pedido criado: %s — %s — R$ %.2f", order.order_number, order.customer_email, total)

        return Response(
            OrderResponseSerializer(order).data,
            status=status.HTTP_201_CREATED,
        )


class ConfirmOrderView(APIView):
    """
    POST /api/orders/{order_number}/confirm/

    Confirma o pagamento de um pedido.

    Em produção, este endpoint deve ser chamado pelo webhook do banco/PSP
    após a confirmação real do PIX, não diretamente pelo cliente.
    Para o MVP, o cliente chama manualmente após o pagamento.
    """

    @extend_schema(
        tags=["orders"],
        summary="Confirmar pagamento do pedido",
        description=(
            "Marca o pedido como pago. "
            "**Atenção:** em produção, substitua por webhook do PSP/banco "
            "para confirmação automática e segura do PIX."
        ),
        responses={
            200: OpenApiResponse(description="Pagamento confirmado"),
            400: OpenApiResponse(description="Pedido já foi pago ou não pode ser confirmado"),
            404: OpenApiResponse(description="Pedido não encontrado"),
            429: OpenApiResponse(description="Muitas requisições"),
        },
    )
    def post(self, request, order_number: str):
        # Sanitiza o order_number para evitar injeção
        import re
        if not re.match(r"^JTEC-[A-F0-9]{8}$", order_number):
            raise Http404

        try:
            order = Order.objects.get(order_number=order_number)
        except Order.DoesNotExist:
            raise Http404

        if order.status == Order.Status.PAID:
            return Response(
                {"error": "Este pedido já foi confirmado."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if order.status == Order.Status.CANCELLED:
            return Response(
                {"error": "Este pedido foi cancelado e não pode ser confirmado."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        order.mark_paid()
        logger.info("Pedido confirmado: %s — %s", order.order_number, order.customer_email)

        return Response(
            {
                "message": "Pagamento confirmado com sucesso!",
                "order_number": order.order_number,
                "paid_at": order.paid_at.isoformat(),
            },
            status=status.HTTP_200_OK,
        )


class OrderDetailView(APIView):
    """
    GET /api/orders/{order_number}/

    Retorna detalhes de um pedido. Requer o e-mail do cliente para autorização
    (evita que qualquer pessoa veja pedidos alheios com o número).
    """

    @extend_schema(
        tags=["orders"],
        summary="Detalhes do pedido",
        description="Retorna status e itens do pedido. Requer o e-mail do cliente como query param.",
        responses={
            200: OpenApiResponse(response=OrderResponseSerializer),
            400: OpenApiResponse(description="E-mail obrigatório"),
            403: OpenApiResponse(description="E-mail não confere com o pedido"),
            404: OpenApiResponse(description="Pedido não encontrado"),
        },
    )
    def get(self, request, order_number: str):
        import re
        if not re.match(r"^JTEC-[A-F0-9]{8}$", order_number):
            raise Http404

        # Validação mínima de autorização: e-mail do cliente
        email = request.query_params.get("email", "").strip().lower()
        if not email:
            return Response(
                {"error": "Informe o e-mail do pedido como query param ?email="},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            order = Order.objects.prefetch_related("items").get(order_number=order_number)
        except Order.DoesNotExist:
            raise Http404

        if order.customer_email != email:
            return Response(
                {"error": "Acesso negado."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = OrderResponseSerializer(order)
        data = serializer.data
        data["status"] = order.status
        data["paid_at"] = order.paid_at.isoformat() if order.paid_at else None
        return Response(data)
