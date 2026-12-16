from django.shortcuts import render
from rest_framework import generics, permissions
from rest_framework.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from rest_framework.response import Response
from rest_framework import status

from .models import BankAccount
from .serializers import BankAccountSerializer
from .models import BankAccount, Wallet, LedgerEntry
from .serializers import BankAccountSerializer, WalletTopUpSerializer

# Create your views here.

class BankAccountCreateAPIView(generics.CreateAPIView):

    serializer_class = BankAccountSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):

        if BankAccount.objects.filter(user=self.request.user).exists():
            raise ValidationError(
                {"error": "Bank account already linked."}
            )

        serializer.save(user=self.request.user)


class WalletTopUpAPIView(generics.GenericAPIView):
    serializer_class = WalletTopUpSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        amount = serializer.validated_data['amount']

        with transaction.atomic():
            bank_account = BankAccount.objects.select_for_update().get(
                user=request.user,
                is_active=True
            )

            wallet = Wallet.objects.select_for_update().get(
                user=request.user
            )

            if bank_account.balance < amount:
                raise ValidationError({
                    "error": "Insufficient bank balance."
                })

            bank_account.balance = F('balance') - amount
            bank_account.save(update_fields=['balance'])

            wallet.balance = F('balance') + amount
            wallet.save(update_fields=['balance'])

            LedgerEntry.objects.create(
                wallet=wallet,
                transaction_type='CREDIT',
                amount=amount,
                description='Wallet top-up from bank account',
                reference_id=f'TOPUP-{request.user.id}-{__import__("uuid").uuid4().hex[:12]}'
            )

        wallet.refresh_from_db()

        return Response({
            "message": "Wallet top-up successful.",
            "topup_amount": str(amount),
            "wallet_balance": str(wallet.balance)
        }, status=status.HTTP_200_OK)
