from django.urls import path
from .views import BankAccountCreateAPIView

urlpatterns = [
    path(
        'bank-accounts/',
        BankAccountCreateAPIView.as_view(),
        name='bank-account-create'
    ),
]