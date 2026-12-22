from django.contrib import admin
from .models import Payment, Refund

# Register your models here.

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'order',
        'amount',
        'status',
        'transaction_id',
        'created_at',
    )

    list_filter = ('status', 'payment_method', 'created_at')

    search_fields = ('transaction_id',)

@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'payment',
        'amount',
        'status',
        'refund_reference',
        'created_at',
    )

    list_filter = ('status', 'created_at')

    search_fields = ('refund_reference',)

    readonly_fields = (
        'payment',
        'amount',
        'refund_reference',
        'created_at',
        'updated_at',
    )