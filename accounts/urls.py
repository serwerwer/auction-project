from django.urls import path

from .views import account_profile, pseudonym_settings, delete_account

urlpatterns = [
    path(
        "profile/",
        account_profile,
        name="account_profile",
    ),
    path(
        "pseudonym/",
        pseudonym_settings,
        name="pseudonym_settings",
    ),
    path(
        "delete/",
        delete_account,
        name="delete_account",
    )
]
