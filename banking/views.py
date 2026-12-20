from django.shortcuts import render
from rest_framework import generics, permissions
from rest_framework.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from rest_framework.response import Response
from rest_framework import status
import uuid
from .serializers import BankAccountSerializer
from .models import BankAccount, Wallet, LedgerEntry, BankTransaction
from .serializers import BankAccountSerializer, WalletTopUpSerializer, LedgerEntrySerializer, BankTransactionSerializer
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination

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

        reference = uuid.uuid4().hex[:12].upper()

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

            # Wallet Credit Entry
            LedgerEntry.objects.create(
                wallet=wallet,
                transaction_type='CREDIT',
                amount=amount,
                description='Wallet top-up from bank account',
                reference_id=f'TOPUP-{reference}'
            )

            # Bank Debit Entry
            BankTransaction.objects.create(
                bank_account=bank_account,
                transaction_type='DEBIT',
                amount=amount,
                description='Bank debit for wallet top-up',
                reference_id=f'TOPUP-{reference}'
            )

        wallet.refresh_from_db()
        bank_account.refresh_from_db()

        return Response({
            "message": "Wallet top-up successful.",
            "topup_amount": str(amount),
            "wallet_balance": str(wallet.balance),
            "bank_balance": str(bank_account.balance)
        }, status=status.HTTP_200_OK)



class TransactionHistoryAPIView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):

        wallet_transactions = LedgerEntry.objects.filter(
            wallet__user=request.user
        ).order_by('-created_at')

        bank_transactions = BankTransaction.objects.filter(
            bank_account__user=request.user
        ).order_by('-created_at')

        wallet_data = LedgerEntrySerializer(
            wallet_transactions,
            many=True
        ).data

        bank_data = BankTransactionSerializer(
            bank_transactions,
            many=True
        ).data

        transactions = []

        for item in wallet_data:
            transactions.append({
                **item,
                'source': 'WALLET'
            })

        for item in bank_data:
            transactions.append({
                **item,
                'source': 'BANK'
            })

        transactions.sort(
            key=lambda item: item['created_at'],
            reverse=True
        )

        paginator = PageNumberPagination()
        paginator.page_size = 5

        page = paginator.paginate_queryset(
            transactions,
            request,
            view=self
        )

        return paginator.get_paginated_response(page)
