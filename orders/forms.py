from django import forms

from accounts.models import phone_validator, pincode_validator


class CheckoutForm(forms.Form):
    """Server-validated checkout form for Indian delivery address and payment method."""

    full_name = forms.CharField(max_length=120)
    phone = forms.CharField(max_length=10, validators=[phone_validator])
    address_line1 = forms.CharField(max_length=255, label='Address Line 1')
    address_line2 = forms.CharField(max_length=255, required=False, label='Address Line 2 (Optional)')
    city = forms.CharField(max_length=100)
    state = forms.CharField(max_length=100)
    pincode = forms.CharField(max_length=6, validators=[pincode_validator], label='6-Digit PIN Code')
    payment_method = forms.ChoiceField(
        choices=[('COD', 'Cash on Delivery'), ('DEMO_ONLINE', 'Demo Online Payment (No Real Money)')],
        widget=forms.RadioSelect,
        initial='COD',
    )
    demo_outcome = forms.ChoiceField(
        choices=[('success', 'Simulate Success'), ('failure', 'Simulate Failure')],
        required=False,
        initial='success',
    )
    idempotency_key = forms.CharField(max_length=64, widget=forms.HiddenInput)
