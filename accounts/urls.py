from django.urls import path

from .views import (
    account_deleted,
    account_profile,
    account_deletion_pending,
    delete_account,
    pseudonym_settings,
    change_public_name,
)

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
    ),
    path(
        "deleted/",
        account_deleted,
        name="account_deleted",
    ),
    path(
        "deletion-requested/",
        account_deletion_pending,
        name="account_deletion_pending",
    ),
    path(
        "public-name/",
        change_public_name,
        name="change_public_name",
    )
]
