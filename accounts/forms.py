from typing import ClassVar

from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.utils.html import format_html


# Add terms, first and last name fields to user registration
class CustomSignupForm(forms.Form):
    first_name = forms.CharField(
        label="Imię",
        max_length=50,
        required=True,
        strip=True,
    )

    last_name = forms.CharField(
        label="Nazwisko",
        max_length=50,
        required=True,
        strip=True,
    )

    # Require acceptance of the auction terms
    terms_accepted = forms.BooleanField(
        label="Akceptuję regulamin aukcji",
        required=True,
        help_text=format_html(
            '<a href="{}" target="_blank" rel="noopener noreferrer">'
            "Przeczytaj regulamin</a>",
            settings.AUCTION_TERMS_URL,
        ),
        error_messages={
            "required": "Aby się zarejestrować, musisz zaakceptować regulamin.",
        },
    )

    # Saving additional fields to our custom User model
    # allauth handles email, password and email verification
    def signup(self, request, user):
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.terms_accepted_at = timezone.now()
        user.terms_version = settings.AUCTION_TERMS_VERSION
        user.save(
            update_fields=[
                "first_name",
                "last_name",
                "terms_accepted_at",
                "terms_version",
            ]
        )


# Use our custom User model
User = get_user_model()


# Allow users to edit their first and last name
# Email and pseudonym are managed separately
class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields: ClassVar[list[str]] = ["first_name", "last_name"]

        labels: ClassVar[dict[str, str]] = {
            "first_name": "Imię",
            "last_name": "Nazwisko",
        }

    # Require both names when updating the profile
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True
