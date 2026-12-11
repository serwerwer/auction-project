from typing import ClassVar

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models

from .managers import UserManager


# Represent both auction participants and administrators
# Reuse Django's built-in password and permission system
class User(AbstractUser):

    # Remove the default username field as users will authenticate using email, phone or Google
    # username is yet another variable to remember, and our app is supposed to be as easy to use for any user as possible
    username = None

    # Use email as the main identifier for Django authentication
    # Each email address can belong to only one account
    email = models.EmailField(unique=True)

    # Use email instead of username for Django authentication
    USERNAME_FIELD = "email"

    # Do not request additional fields when creating a superuser
    REQUIRED_FIELDS: ClassVar[list[str]] = []

    # Use our custom manager to create users without usernames
    # The manager defines how users and superusers are created
    objects = UserManager()

    # Choose whether to show the pseudonym in public bid history
    use_pseudonym = models.BooleanField(default=False)

    # Limit the number of personal name changes to 3
    NAME_CHANGE_LIMIT: ClassVar[int] = 3

    # Store the number of completed personal name changes
    name_change_count = models.PositiveSmallIntegerField(default=0)

    # Store the date when the user accepted the terms
    # (this works as the is_accepted variable)
    terms_accepted_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    # Store the accepted version of the terms
    terms_version = models.CharField(
        max_length=20,
        blank=True,
        default="",
    )

    # Calculate how many personal name changes are still available
    @property
    def remaining_name_changes(self):
        return max(0, self.NAME_CHANGE_LIMIT - self.name_change_count)

    # Display the email when representing a user as text
    def __str__(self):
        return self.email

    @property
    def public_bidder_name(self):
        # show the accepted pseudonym when available
        pseudonym = getattr(self, "auction_pseudonym", None)

        if self.use_pseudonym and pseudonym and pseudonym.accepted_at:
            return pseudonym.name

        # otherwise, show the real name of the user
        full_name = f"{self.first_name} {self.last_name}".strip()

        return full_name or "Uczestnik"


# Store predefined pseudonyms that users can randomly draw
class Pseudonym(models.Model):
    # Store unique names, so the same pseudonym cannot exist twice
    name = models.CharField(max_length=50, unique=True)

    # Connect an accepted pseudonym to one user only
    # Keep the pseudonym reserved even if the user account is deleted
    assigned_to = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="auction_pseudonym",
    )

    # Store when the user permanently accepted the pseudonym
    # Empty value means the pseudonym has not been accepted yet
    accepted_at = models.DateTimeField(
        null=True,
        blank=True,
        editable=False,
    )

    # Set Polish names for the Django Admin panel
    class Meta:
        verbose_name = "Pseudonim"
        verbose_name_plural = "Pseudonimy"

    # Display the pseudonym instead of the deafault ID
    def __str__(self):
        return self.name


# Class handling the deletion requests for accounts
# with bid history
class AccountDeletionRequest(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deletion_request",
    )

    requested_at = models.DateTimeField(auto_now_add=True)

    had_bids = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Żądanie usunięcia konta"
        verbose_name_plural = "Żądanie usunięcia kont"

    def __str__(self):
        return f"Żądanie usunięcia konta #{self.pk}"
