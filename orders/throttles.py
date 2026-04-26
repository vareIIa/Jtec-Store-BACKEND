from rest_framework.throttling import AnonRateThrottle


class OrderCreateThrottle(AnonRateThrottle):
    """Throttle específico para criação de pedidos: mais restritivo que o global."""
    scope = "order_create"
