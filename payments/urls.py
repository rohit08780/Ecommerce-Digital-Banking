from django.urls import path
from .views import PaymentCreateAPIView

urlpatterns = [
    path('payments/', PaymentCreateAPIView.as_view(), name='create-payment'),
]