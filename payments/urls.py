from django.urls import path
from .views import PaymentCreateAPIView, PaymentSuccessAPIView

urlpatterns = [
    path('payments/', PaymentCreateAPIView.as_view(), name='create-payment'),
    path('payments/<int:payment_id>/success/', PaymentSuccessAPIView.as_view(), name='payment-success'),
]