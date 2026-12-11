from django.urls import path

from .views import (
    account_deleted,
    account_deletion_pending,
    account_profile,
    change_public_name,
    delete_account,
    pseudonym_settings,
    draw_signup_pseudonym,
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
    ),
    path(
        "signup/draw-pseudonym/",
        draw_signup_pseudonym,
        name="draw_signup_pseudonym",
    ),
]
