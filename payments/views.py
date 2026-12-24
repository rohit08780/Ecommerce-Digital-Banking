
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import get_random_string

from orders.models import Order, create_order_status_history
from .models import Payment, Refund
from .serializers import PaymentSerializer
from banking.models import Wallet, LedgerEntry, BankAccount, BankTransaction

# Create your views here.

class PaymentCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        order_id = request.data.get('order')

        order = get_object_or_404(
            Order.objects.select_for_update(),
            id=order_id,
            user=request.user
        )

        if order.status != 'PENDING_PAYMENT':
            return Response(
                {'error': 'Order is not pending payment.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        if Payment.objects.filter(
            order=order,
            status='SUCCESS'
        ).exists():
            return Response(
                {'error': 'Payment already completed.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if Payment.objects.filter(
            order=order,
            status='PENDING'
        ).exists():
            return Response(
                {'error': 'A pending payment already exists.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if (not order.payment_expires_at or order.payment_expires_at <= timezone.now()):
            return Response(
                {'error': 'Payment time has expired.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        payment = Payment.objects.create(
            order=order,
            amount=order.total_amount,
            status='PENDING'
        )

        serializer = PaymentSerializer(payment)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )

class PaymentSuccessAPIView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, payment_id):

        payment = get_object_or_404(
            Payment.objects.select_for_update(),
            id=payment_id,
            order__user=request.user
        )

        order = Order.objects.select_for_update().get(
            id=payment.order_id
        )

        if payment.status == 'SUCCESS':
            return Response(
                {'message': 'Payment already successful.'},
                status=status.HTTP_200_OK
            )

        if payment.status != 'PENDING':
            return Response(
                {'error': 'Payment is not pending.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if order.status != 'PENDING_PAYMENT':
            return Response(
                {'error': 'Order is not pending payment.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if (
            not order.payment_expires_at
            or order.payment_expires_at <= timezone.now()
        ):
            return Response(
                {'error': 'Payment time has expired.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        payment.status = 'SUCCESS'
        payment.transaction_id = f"TXN-{get_random_string(12).upper()}"
        payment.save()

        old_status = order.status

        order.status = 'CONFIRMED'
        order.save(update_fields=['status', 'updated_at'])

        create_order_status_history(
            order=order,
            old_status=old_status,
            new_status=order.status,
            changed_by=request.user,
            note='Order confirmed after successful payment.'
        )

        return Response({
            'message': 'Payment successful.',
            'payment_status': payment.status,
            'order_status': order.status,
            'transaction_id': payment.transaction_id
        }, status=status.HTTP_200_OK)

class PaymentFailureAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, payment_id):
        payment = get_object_or_404(
            Payment.objects.select_for_update(),
            id=payment_id,
            order__user=request.user
        )

        order = Order.objects.select_for_update().get(
            id=payment.order_id
        )

        if payment.status == 'FAILED':
            return Response(
                {'message': 'Payment already failed.'},
                status=status.HTTP_200_OK
            )

        if payment.status != 'PENDING':
            return Response(
                {'error': 'Payment is not pending.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if order.status != 'PENDING_PAYMENT':
            return Response(
                {'error': 'Order is not pending payment.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if (
            not order.payment_expires_at
            or order.payment_expires_at <= timezone.now()
        ):
            return Response(
                {'error': 'Payment time has expired.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        payment.status = 'FAILED'
        payment.save(update_fields=['status', 'updated_at'])

        return Response({
            'message': 'Payment failed.',
            'payment_status': payment.status,
            'order_status': order.status
        }, status=status.HTTP_200_OK)

class WalletPaymentAPIView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        order_id = request.data.get('order')

        order = get_object_or_404(
            Order.objects.select_for_update(),
            id=order_id,
            user=request.user
        )

        if order.status != 'PENDING_PAYMENT':
            return Response(
                {'error': 'Order is not pending payment.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if (
            not order.payment_expires_at
            or order.payment_expires_at <= timezone.now()
        ):
            return Response(
                {'error': 'Payment time has expired.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if Payment.objects.filter(
            order=order,
            status__in=['PENDING', 'SUCCESS']
        ).exists():
            return Response(
                {'error': 'Payment already exists for this order.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        wallet = get_object_or_404(
            Wallet.objects.select_for_update(),
            user=request.user
        )

        if wallet.balance < order.total_amount:
            return Response(
                {'error': 'Insufficient wallet balance.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        wallet.balance -= order.total_amount
        wallet.save(update_fields=['balance', 'updated_at'])

        payment = Payment.objects.create(
            order=order,
            amount=order.total_amount,
            status='SUCCESS',
            payment_method='WALLET',
            transaction_id=f"WALLET-{get_random_string(12).upper()}"
        )

        LedgerEntry.objects.create(
            wallet=wallet,
            transaction_type='DEBIT',
            amount=order.total_amount,
            description=f'Payment for Order #{order.id}',
            reference_id=f'PAY-{payment.id}'
        )

        old_status = order.status

        order.status = 'CONFIRMED'
        order.save(update_fields=['status', 'updated_at'])

        create_order_status_history(
            order=order,
            old_status=old_status,
            new_status=order.status,
            changed_by=request.user,
            note='Order confirmed after successful wallet payment.'
        )

        return Response({
            'message': 'Wallet payment successful.',
            'payment_status': payment.status,
            'order_status': order.status,
            'amount_paid': str(payment.amount),
            'wallet_balance': str(wallet.balance),
            'transaction_id': payment.transaction_id
        }, status=status.HTTP_200_OK)


class BankPaymentAPIView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        order_id = request.data.get('order')

        order = get_object_or_404(
            Order.objects.select_for_update(),
            id=order_id,
            user=request.user
        )

        if order.status != 'PENDING_PAYMENT':
            return Response(
                {'error': 'Order is not pending payment.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if (
            not order.payment_expires_at
            or order.payment_expires_at <= timezone.now()
        ):
            return Response(
                {'error': 'Payment time has expired.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if Payment.objects.filter(
            order=order,
            status__in=['PENDING', 'SUCCESS']
        ).exists():
            return Response(
                {'error': 'Payment already exists for this order.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        bank_account = get_object_or_404(
            BankAccount.objects.select_for_update(),
            user=request.user,
            is_active=True
        )

        if bank_account.balance < order.total_amount:
            return Response(
                {'error': 'Insufficient bank balance.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Deduct bank balance
        bank_account.balance -= order.total_amount
        bank_account.save(update_fields=['balance'])

        # Create successful payment
        payment = Payment.objects.create(
            order=order,
            amount=order.total_amount,
            status='SUCCESS',
            payment_method='BANK',
            transaction_id=f"BANK-{get_random_string(12).upper()}"
        )

        # Record bank debit transaction
        BankTransaction.objects.create(
            bank_account=bank_account,
            transaction_type='DEBIT',
            amount=order.total_amount,
            description=f'Payment for Order #{order.id}',
            reference_id=f'BANK-PAY-{payment.id}'
        )

        # Confirm order
        old_status = order.status

        order.status = 'CONFIRMED'
        order.save(update_fields=['status', 'updated_at'])

        create_order_status_history(
            order=order,
            old_status=old_status,
            new_status=order.status,
            changed_by=request.user,
            note='Order confirmed after successful bank payment.'
        )

        return Response({
            'message': 'Bank payment successful.',
            'payment_status': payment.status,
            'order_status': order.status,
            'amount_paid': str(payment.amount),
            'bank_balance': str(bank_account.balance),
            'transaction_id': payment.transaction_id
        }, status=status.HTTP_200_OK)

class RefundCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, payment_id):

        # First identify the payment belonging to this user
        payment_lookup = get_object_or_404(
            Payment,
            id=payment_id,
            order__user=request.user
        )

        # Lock order first to maintain consistent lock order
        order = get_object_or_404(
            Order.objects.select_for_update(),
            id=payment_lookup.order_id,
            user=request.user
        )

        # Lock payment
        payment = get_object_or_404(
            Payment.objects.select_for_update(),
            id=payment_id,
            order=order
        )

        if payment.status != 'SUCCESS':
            return Response(
                {'error': 'Only successful payments can be refunded.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if Refund.objects.filter(payment=payment).exists():
            return Response(
                {'error': 'Refund already exists for this payment.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if payment.payment_method not in ['WALLET', 'BANK']:
            return Response(
                {'error': 'Refund is not supported for this payment method.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        refund_reference = f"REFUND-{get_random_string(12).upper()}"

        if payment.payment_method == 'WALLET':

            wallet = get_object_or_404(
                Wallet.objects.select_for_update(),
                user=request.user
            )

            wallet.balance += payment.amount
            wallet.save(update_fields=['balance', 'updated_at'])

            refund = Refund.objects.create(
                payment=payment,
                amount=payment.amount,
                status='SUCCESS',
                refund_reference=refund_reference,
                reason='Full refund to wallet'
            )

            LedgerEntry.objects.create(
                wallet=wallet,
                transaction_type='CREDIT',
                amount=payment.amount,
                description=f'Refund for Order #{order.id}',
                reference_id=refund_reference
            )

            balance = wallet.balance

        elif payment.payment_method == 'BANK':

            bank_account = get_object_or_404(
                BankAccount.objects.select_for_update(),
                user=request.user,
                is_active=True
            )

            bank_account.balance += payment.amount
            bank_account.save(update_fields=['balance'])

            refund = Refund.objects.create(
                payment=payment,
                amount=payment.amount,
                status='SUCCESS',
                refund_reference=refund_reference,
                reason='Full refund to bank account'
            )

            BankTransaction.objects.create(
                bank_account=bank_account,
                transaction_type='CREDIT',
                amount=payment.amount,
                description=f'Refund for Order #{order.id}',
                reference_id=refund_reference
            )

            balance = bank_account.balance

        return Response({
            'message': 'Refund successful.',
            'refund_id': refund.id,
            'payment_id': payment.id,
            'payment_method': payment.payment_method,
            'refund_amount': str(refund.amount),
            'refund_status': refund.status,
            'refund_reference': refund.refund_reference,
            'updated_balance': str(balance)
        }, status=status.HTTP_200_OK)

