from django.contrib import admin
from .models import BankAccount, Wallet, LedgerEntry

# Register your models here.
@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'user',
        'account_number',
        'bank_name',
        'account_holder_name',
        'balance',
        'is_active',
        'created_at',
    )

    list_filter = ('is_active', 'bank_name')

    search_fields = (
        'account_number',
        'account_holder_name',
        'user__username',
    )

@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'user',
        'balance',
        'created_at',
        'updated_at',
    )

    search_fields = (
        'user__username',
    )

@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'wallet',
        'transaction_type',
        'amount',
        'reference_id',
        'created_at',
    )

    list_filter = (
        'transaction_type',
        'created_at',
    )

    search_fields = (
        'reference_id',
        'wallet__user__username',
    )

    readonly_fields = (
        'wallet',
        'transaction_type',
        'amount',
        'description',
        'reference_id',
        'created_at',
    )