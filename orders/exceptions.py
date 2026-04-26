"""
Handler de exceções customizado — retorna JSON estruturado e não expõe
informações internas em produção.
"""
import logging
from django.conf import settings
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Wrapper sobre o handler padrão do DRF.
    - Erros de validação: retorna campo + mensagens detalhadas.
    - Erros internos (500): loga o traceback mas retorna mensagem genérica.
    """
    response = exception_handler(exc, context)

    if response is not None:
        # Normaliza a estrutura de erros para { "error": "...", "detail": {...} }
        original = response.data
        if isinstance(original, dict) and "detail" not in original:
            response.data = {"error": "Dados inválidos.", "fields": original}
        elif isinstance(original, str):
            response.data = {"error": original}
        return response

    # Exceção não tratada (500)
    logger.exception("Unhandled exception in %s", context.get("view"))
    if settings.DEBUG:
        raise exc  # em debug, re-lança para mostrar traceback completo
    return Response(
        {"error": "Erro interno. Tente novamente em alguns instantes."},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
