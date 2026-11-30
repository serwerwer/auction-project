from django.urls import path

from .views import (
    account_deleted,
    account_profile,
    acocunt_deletion_pending,
    delete_account,
    pseudonym_settings,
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
        acocunt_deletion_pending,
        name="acocunt_deletion_pending",
    ),
]
