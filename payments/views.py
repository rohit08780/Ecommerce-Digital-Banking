from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404

from orders.models import Order
from .models import Payment
from .serializers import PaymentSerializer

# Create your views here.

class PaymentCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        order_id = request.data.get('order')

        order = get_object_or_404(
            Order,
            id=order_id,
            user=request.user
        )

        if order.status != 'PENDING_PAYMENT':
            return Response(
                {'error': 'Order is not pending payment.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not order.payment_expires_at or order.payment_expires_at <= __import__('django').utils.timezone.now():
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