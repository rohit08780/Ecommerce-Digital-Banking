from django.urls import path
from .views import (
    PaymentCreateAPIView,
    PaymentSuccessAPIView,
    PaymentFailureAPIView,
    WalletPaymentAPIView,
    BankPaymentAPIView,
    RefundCreateAPIView,
)

urlpatterns = [
    path('', PaymentCreateAPIView.as_view(), name='create-payment'),
    path('<int:payment_id>/success/', PaymentSuccessAPIView.as_view(), name='payment-success'),
    path('<int:payment_id>/failure/', PaymentFailureAPIView.as_view(), name='payment-failure'),
    path('wallet/', WalletPaymentAPIView.as_view(), name='wallet-payment'),
    path('bank/', BankPaymentAPIView.as_view(), name='bank-payment'),
    path('<int:payment_id>/refund/', RefundCreateAPIView.as_view(), name='create-refund'),
]
