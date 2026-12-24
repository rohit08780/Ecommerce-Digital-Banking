from django.urls import path
from .views import CheckoutAPIView, OrderCancellationAPIView, AdminOrderStatusUpdateAPIView, CustomerOrderListAPIView, CustomerOrderDetailAPIView, OrderTrackingAPIView


urlpatterns = [
    path('orders/checkout/', CheckoutAPIView.as_view(), name='checkout'),
    path('orders/', CustomerOrderListAPIView.as_view(), name='order-list'),
    path('orders/<int:order_id>/', CustomerOrderDetailAPIView.as_view(), name='order-detail'),
    path('orders/<int:order_id>/cancel/', OrderCancellationAPIView.as_view(), name='order-cancel'),
    path('orders/<int:order_id>/status/', AdminOrderStatusUpdateAPIView.as_view(), name='admin-order-status-update'),
    path('orders/<int:order_id>/tracking/', OrderTrackingAPIView.as_view(), name='order-tracking'),
]
