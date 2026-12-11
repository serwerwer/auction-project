from typing import ClassVar

from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.utils.html import format_html
from .name_validation import validate_personal_name

# Add terms, first and last name fields to user registration
class CustomSignupForm(forms.Form):
    first_name = forms.CharField(
        label="Imię",
        min_length=2,
        max_length=30,
        required=True,
        strip=True,
        validators=[validate_personal_name],
    )

    last_name = forms.CharField(
        label="Nazwisko",
        min_length=2,
        max_length=35,
        required=True,
        strip=True,
        validators=[validate_personal_name],
    )

    # Allow users to choose a pseudonym during registration
    pseudonym_choice = forms.ChoiceField(
        choices=[
            ("now", "Chcę wylosować pseudonim"),
            ("later", "Wylosuję pseudonim później w panelu „Moje konto”"),
        ],
        widget=forms.RadioSelect,
        initial="later",
        required=False,
    )

    # Store the id of the currently drawn pseudonym
    pseudonym_candidate = forms.IntegerField(
        required=False,
        min_value=1,
        widget=forms.HiddenInput,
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

        # Permanently assign the selected pseudonym
        if self.cleaned_data.get("pseudonym_choice") == "now":
            candidate = self.signup_pseudonym

            candidate.assigned_to = user
            candidate.accepted_at = timezone.now()
            candidate.save(update_fields=["assigned_to", "accepted_at"])

            # Use the pseudonym immediately after acceptance
            user.use_pseudonym = True
            user.save(update_fields=["use_pseudonym"])

        request.session.pop("signup_pseudonym_candidate", None)

# Use our custom User model
User = get_user_model()


# Allow users to edit their first and last name
# Email and pseudonym are managed separately
class ProfileForm(forms.ModelForm):

    # Apply the same rules as during registratioon
    first_name = forms.CharField(
        label="Imię",
        min_length=2,
        max_length=30,
        required=True,
        strip=True,
        validators=[validate_personal_name],
    )
    
    last_name = forms.CharField(
        label="Nazwisko",
        min_length=2,
        max_length=35,
        required=True,
        strip=True,
        validators=[validate_personal_name],
    )
    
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
