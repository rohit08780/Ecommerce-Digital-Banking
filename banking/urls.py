from django.urls import path
from .views import BankAccountCreateAPIView, WalletTopUpAPIView, TransactionHistoryAPIView

urlpatterns = [
    path('bank-accounts/', BankAccountCreateAPIView.as_view(), name='bank-account-create'),
    path('wallet/topup/', WalletTopUpAPIView.as_view(), name='wallet-topup'),
    path('transactions/', TransactionHistoryAPIView.as_view(), name='transaction-history'),
]