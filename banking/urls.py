from django.urls import path
from .views import BankAccountCreateAPIView, WalletTopUpAPIView

urlpatterns = [
    path('bank-accounts/', BankAccountCreateAPIView.as_view(), name='bank-account-create'),
    path('wallet/topup/', WalletTopUpAPIView.as_view(), name='wallet-topup'),
]