from django.shortcuts import render
from rest_framework import generics, permissions
from rest_framework.exceptions import ValidationError

from .models import BankAccount
from .serializers import BankAccountSerializer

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