from django.urls import path
from .views import CheckoutAPIView, OrderCancellationAPIView


urlpatterns = [
    path('orders/checkout/', CheckoutAPIView.as_view(), name='checkout'),
    path('orders/<int:order_id>/cancel/', OrderCancellationAPIView.as_view(), name='order-cancel'),
]
