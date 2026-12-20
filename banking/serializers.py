from rest_framework import serializers
from .models import BankAccount, LedgerEntry, BankTransaction
from decimal import Decimal

class BankAccountSerializer(serializers.ModelSerializer):

    masked_account_number = serializers.SerializerMethodField()

    class Meta:
        model = BankAccount

        fields = (
            'id',
            'account_number',
            'masked_account_number',
            'bank_name',
            'account_holder_name',
            'balance',
            'is_active',
            'created_at',
        )

        read_only_fields = (
            'id',
            'masked_account_number',
            'balance',
            'is_active',
            'created_at',
        )
        extra_kwargs = {
            'account_number': {'write_only': True},
        }

    def get_masked_account_number(self, obj):
        return "******" + obj.account_number[-4:]

    def validate_account_number(self, value):
        if not value.isdigit():
            raise serializers.ValidationError(
                "Account number must contain only digits."
            )

        if len(value) < 10:
            raise serializers.ValidationError(
                "Account number must be at least 10 digits."
            )

        return value

class WalletTopUpSerializer(serializers.Serializer):
    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.01')
    )


class LedgerEntrySerializer(serializers.ModelSerializer):

    class Meta:
        model = LedgerEntry

        fields = (
            'id',
            'transaction_type',
            'amount',
            'description',
            'reference_id',
            'created_at',
        )

        read_only_fields = fields


class BankTransactionSerializer(serializers.ModelSerializer):

    class Meta:
        model = BankTransaction

        fields = (
            'id',
            'transaction_type',
            'amount',
            'description',
            'reference_id',
            'created_at',
        )

        read_only_fields = fields
