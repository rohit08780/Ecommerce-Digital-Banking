from django.shortcuts import render
from decimal import Decimal
from django.utils import timezone
from datetime import timedelta

from django.db import transaction
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from carts.models import Cart
from products.models import Product
from .models import Order, OrderItem
from .serializers import OrderSerializer
from django.db.models import F
from django.shortcuts import get_object_or_404

# Create your views here.

class CheckoutAPIView(generics.GenericAPIView):

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        cart = Cart.objects.filter(user=request.user).first()

        if not cart or not cart.items.exists():
            return Response(
                {'message': 'Your cart is empty.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        cart_items = list(cart.items.select_related('product'))

        product_ids = [item.product_id for item in cart_items]

        products = Product.objects.select_for_update().filter(
            id__in=product_ids,
            is_active=True
        )

        products_by_id = {
            product.id: product for product in products
        }

        total_amount = Decimal('0.00')

        for item in cart_items:
            product = products_by_id.get(item.product_id)

            if not product:
                return Response(
                    {'message': f'{item.product.name} is not available.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if item.quantity > product.stock:
                return Response(
                    {
                        'message': 'Insufficient stock.',
                        'product': product.name,
                        'available_stock': product.stock
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            total_amount += product.price * item.quantity

        order = Order.objects.create(
            user=request.user,
            total_amount=total_amount,
            status='PENDING_PAYMENT',
            payment_expires_at=timezone.now() + timedelta(minutes=10)
        )

        for item in cart_items:
            product = products_by_id[item.product_id]

            OrderItem.objects.create(
                order=order,
                product=product,
                product_name=product.name,
                product_price=product.price,
                quantity=item.quantity,
                subtotal=product.price * item.quantity
            )

            product.stock -= item.quantity
            product.save(update_fields=['stock'])

        cart.items.all().delete()

        return Response(
            {
                'message': 'Checkout successful. Payment is pending.',
                'order': OrderSerializer(order).data
            },
            status=status.HTTP_201_CREATED
        )


class OrderCancellationAPIView(generics.GenericAPIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, order_id):

        order = get_object_or_404(
            Order.objects.select_for_update(),
            id=order_id,
            user=request.user
        )

        if order.status != 'PENDING_PAYMENT':
            return Response(
                {
                    'error': 'Only pending payment orders can be cancelled.',
                    'order_status': order.status
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if (
            order.payment_expires_at
            and order.payment_expires_at <= timezone.now()
        ):
            return Response(
                {'error': 'Payment time has expired. Order will be cancelled by expiry process.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        order_items = list(order.items.all())

        for item in order_items:

            Product.objects.filter(
                id=item.product_id
            ).update(
                stock=F('stock') + item.quantity
            )

        order.status = 'CANCELLED'
        order.save(update_fields=['status', 'updated_at'])

        return Response(
            {
                'message': 'Order cancelled successfully.',
                'order_id': order.id,
                'order_status': order.status,
                'stock_restored': True
            },
            status=status.HTTP_200_OK
        )
