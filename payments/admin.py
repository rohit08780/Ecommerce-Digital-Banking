from django.contrib import admin
from .models import Payment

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

    list_filter = ('status', 'created_at')

    search_fields = ('transaction_id',)