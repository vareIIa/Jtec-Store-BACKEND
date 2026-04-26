from django.urls import path
from .views import CreateOrderView, ConfirmOrderView, OrderDetailView

urlpatterns = [
    path("create/",                   CreateOrderView.as_view(),  name="order-create"),
    path("<str:order_number>/confirm/", ConfirmOrderView.as_view(), name="order-confirm"),
    path("<str:order_number>/",         OrderDetailView.as_view(),  name="order-detail"),
]
