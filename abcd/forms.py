# Optional: abcd/forms.py
from django import forms
from .models import PaymentTransaction


class PaymentForm(forms.ModelForm):
    class Meta:
        model = PaymentTransaction
        fields = ['payment_method', 'card_number', 'bank_account', 'upi_id']
