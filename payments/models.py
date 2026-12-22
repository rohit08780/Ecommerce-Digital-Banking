from django.db import models
from orders.models import Order

# Create your models here.

class Payment(models.Model):

    PAYMENT_STATUS = (
        ('PENDING', 'Pending'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
    )

    PAYMENT_METHOD_CHOICES = (
        ('MOCK', 'Mock Payment'),
        ('WALLET', 'Wallet'),
        ('BANK', 'Bank'),
    )

    order = models.ForeignKey(
        Order,
        on_delete=models.PROTECT,
        related_name='payments'
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='MOCK'
    )

    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS,
        default='PENDING'
    )

    transaction_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['order'],
                condition=models.Q(status='PENDING'),
                name='unique_pending_payment_per_order'
            )
        ]
    def __str__(self):
        return f"Payment {self.id} - {self.status}"

class Refund(models.Model):

    REFUND_STATUS = (
        ('PENDING', 'Pending'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
    )

    payment = models.OneToOneField(
        Payment,
        on_delete=models.PROTECT,
        related_name='refund'
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=REFUND_STATUS,
        default='PENDING'
    )

    refund_reference = models.CharField(
        max_length=100,
        unique=True
    )

    reason = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name='refund_amount_positive'
            )
        ]

    def __str__(self):
        return f"Refund {self.id} - {self.status}"