from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from orders.models import Order
from products.models import Product


class Command(BaseCommand):

    help = 'Cancel expired pending orders and restore product stock'

    def handle(self, *args, **kwargs):

        current_time = timezone.now()

        expired_orders = Order.objects.filter(
            status='PENDING_PAYMENT',
            payment_expires_at__lte=current_time
        )

        expired_count = 0

        for order in expired_orders:

            with transaction.atomic():

                locked_order = Order.objects.select_for_update().get(
                    id=order.id
                )

                if locked_order.status != 'PENDING_PAYMENT':
                    continue

                if (
                    not locked_order.payment_expires_at
                    or locked_order.payment_expires_at > timezone.now()
                ):
                    continue

                order_items = list(
                    locked_order.items.select_related('product')
                )

                for item in order_items:

                    product = Product.objects.select_for_update().get(
                        id=item.product_id
                    )

                    product.stock += item.quantity

                    product.save(update_fields=['stock'])

                locked_order.status = 'CANCELLED'
                locked_order.save(update_fields=['status', 'updated_at'])

                expired_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'{expired_count} expired order(s) cancelled and stock restored.'
            )
        )