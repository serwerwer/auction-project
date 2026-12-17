from decimal import Decimal

from django import forms


class BidForm(forms.Form):
    amount = forms.DecimalField(
        max_digits=5, decimal_places=0, max_value=Decimal("50000.00")
    )

    accept_payment = forms.BooleanField(required=True)
    public_name = forms.ChoiceField(
        choices=[
            ("real_name", "Imię i nazwisko"),
            ("pseudonym", "Pseudonim"),
        ],
        required=True,
    )
