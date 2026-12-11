from django.contrib import messages
from django.contrib.auth import get_user_model, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST
from django.views.decorators.cache import never_cache
from django.http import JsonResponse
from auctions.models import Bid

from .forms import ProfileForm
from .models import AccountDeletionRequest, Pseudonym

from allauth.account.views import SignupView

# Get our custom User model
User = get_user_model()

# Allow users to draw a pseudonym before creating an account
@require_POST
@never_cache
def draw_signup_pseudonym(request):

    current_id = request.session.get("signup_pseudonym_candidate")

    # Only draw pseudonyms that have never been accepted
    available = Pseudonym.objects.filter(
        assigned_to__isnull=True,
        accepted_at__isnull=True,
    )

    # Prefer a different pseudonym when one is available
    alternative = available.exclude(pk=current_id).order_by("?").first()
    candidate = alternative or available.order_by("?").first()

    if candidate is None:
        request.session.pop("signup_pseudonym_candidate", None)

        return JsonResponse(
            {"error": "Brak wolnych pseudonimów."},
            status=409,
        )

    # Drawing does not reserve the pseudonym
    request.session["signup_pseudonym_candidate"] = candidate.pk

    return JsonResponse(
        {
            "id": candidate.pk,
            "name": candidate.name,
        }
    )

# Extend the allauth signup view to handle pseudonym acceptance
class AuctionSignupView(SignupView):

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = context["form"]

        context["signup_pseudonym_name"] = ""

        if form.is_bound:
            candidate_id = form["pseudonym_candidate"].value()
            session_id = self.request.session.get(
                "signup_pseudonym_candidate"
            )

            if session_id is not None and str(session_id) == str(candidate_id):
                candidate = Pseudonym.objects.filter(
                    pk=session_id,
                    assigned_to__isnull=True,
                    accepted_at__isnull=True,
                ).first()

                if candidate is not None:
                    context["signup_pseudonym_name"] = candidate.name

        return context

    def form_valid(self, form):

        # Keep user creation and pseudonym acceptance in one transaction
        with transaction.atomic():

            if form.cleaned_data.get("pseudonym_choice") == "now":

                candidate_id = form.cleaned_data.get("pseudonym_candidate")
                session_id = self.request.session.get(
                    "signup_pseudonym_candidate"
                )

                if candidate_id is None or candidate_id != session_id:
                    form.add_error(
                        "pseudonym_choice",
                        "Wylosuj pseudonim przed rejestracją.",
                    )
                    return self.form_invalid(form)

                # Lock the candidate before creating the user account
                candidate = (
                    Pseudonym.objects.select_for_update()
                    .filter(
                        pk=candidate_id,
                        assigned_to__isnull=True,
                        accepted_at__isnull=True,
                    )
                    .first()
                )

                if candidate is None:
                    form.add_error(
                        "pseudonym_choice",
                        "Pseudonim jest już niedostępny. Wylosuj kolejny.",
                    )
                    return self.form_invalid(form)

                form.signup_pseudonym = candidate

            return super().form_valid(form)

# Allow logged-in users to draw and accept pseudonyms
@login_required
@require_http_methods(["GET", "POST"])
def pseudonym_settings(request):
    # Check whether the user already accepted a pseudonym
    accepted = Pseudonym.objects.filter(
        assigned_to=request.user,
        accepted_at__isnull=False,
    ).first()

    if accepted:
        # Clear any old candidate after permanent acceptance
        request.session.pop("pseudonym_candidate", None)

        # Visibility changes are handled on the account profile page
        if request.method == "POST":
            messages.error(request, "Nieznana operacja.")
            return redirect("pseudonym_settings")

        return render(
            request,
            "accounts/pseudonym.html",
            {"accepted": accepted},
        )

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "draw":
            # Read the candidate shown in the previous draw
            current_id = request.session.get("pseudonym_candidate")

            # Only draw pseudonyms that have never been accepted
            available = Pseudonym.objects.filter(
                assigned_to__isnull=True,
                accepted_at__isnull=True,
            )

            # Prefer a different pseudonym when one is available
            alternative = available.exclude(pk=current_id).order_by("?").first()
            candidate = alternative or available.order_by("?").first()

            if candidate is None:
                request.session.pop("pseudonym_candidate", None)
                messages.error(request, "Brak wolnych pseudonimów.")
            else:
                # Drawing does not reserve the pseudonym
                request.session["pseudonym_candidate"] = candidate.pk

            return redirect("pseudonym_settings")

        if action == "accept":
            candidate_id = request.session.get("pseudonym_candidate")

            if candidate_id is None:
                messages.error(request, "Najpierw wylosuj pseudonim.")
                return redirect("pseudonym_settings")

            with transaction.atomic():
                # Lock the user to prevent multiple simultaneous acceptances
                locked_user = User.objects.select_for_update().get(pk=request.user.pk)

                existing = Pseudonym.objects.filter(
                    assigned_to=locked_user,
                    accepted_at__isnull=False,
                ).first()

                if existing is not None:
                    messages.info(request, "Masz już przypisany pseudonim.")
                else:
                    # Lock the candidate before checking whether it is still free
                    candidate = (
                        Pseudonym.objects.select_for_update()
                        .filter(
                            pk=candidate_id,
                            assigned_to__isnull=True,
                            accepted_at__isnull=True,
                        )
                        .first()
                    )

                    if candidate is None:
                        messages.error(
                            request,
                            "Pseudonim jest już niedostępny. Wylosuj kolejny.",
                        )
                    else:
                        # Permanently assign the pseudonym to this user
                        candidate.assigned_to = locked_user
                        candidate.accepted_at = timezone.now()
                        candidate.save(update_fields=["assigned_to", "accepted_at"])

                        # Use the pseudonym immediately after acceptance
                        locked_user.use_pseudonym = True
                        locked_user.save(update_fields=["use_pseudonym"])
                        messages.success(
                            request,
                            "Pseudonim został przypisany na stałe.",
                        )

            request.session.pop("pseudonym_candidate", None)
            return redirect("pseudonym_settings")

        messages.error(request, "Nieznana operacja.")
        return redirect("pseudonym_settings")

    # Show the previous candidate only while it is available
    candidate_id = request.session.get("pseudonym_candidate")
    candidate = Pseudonym.objects.filter(
        pk=candidate_id,
        assigned_to__isnull=True,
        accepted_at__isnull=True,
    ).first()

    return render(
        request,
        "accounts/pseudonym.html",
        {"accepted": None, "candidate": candidate},
    )


# Update the user's public name from the account profile page
@login_required
@require_POST
def change_public_name(request):
    action = request.POST.get("action")

    if action == "use_real_name":
        request.user.use_pseudonym = False
    elif action == "use_pseudonym":
        # Only accepted pseudonyms can be displayed publicly
        has_pseudonym = Pseudonym.objects.filter(
            assigned_to=request.user,
            accepted_at__isnull=False,
        ).exists()

        if not has_pseudonym:
            messages.error(request, "Najpierw zaakceptuj pseudonim.")
            return redirect("account_profile")

        request.user.use_pseudonym = True
    else:
        messages.error(request, "Nieznana operacja.")
        return redirect("account_profile")

    request.user.save(update_fields=["use_pseudonym"])
    messages.success(request, "Widoczność została zmieniona.")
    return redirect("account_profile")

# Display and update the user's account details
@login_required
@require_http_methods(["GET", "POST"])
def account_profile(request):
    if request.method == "POST":
        with transaction.atomic():

            # Lock the user to prevent simultaneous name changes
            locked_user = User.objects.select_for_update().get(
                pk=request.user.pk,
            )

            form = ProfileForm(request.POST, instance=locked_user)

            if form.is_valid():

                # Check whether the personal names have actually changed
                if not form.has_changed():
                    messages.info(request, "Nie wprowadzono żadnych zmian.")
                    return redirect("account_profile")

                # Prevent changes after reaching the name change limit
                if locked_user.remaining_name_changes == 0:
                    messages.error(
                        request,
                        "Limit zmian imienia i nazwiska został wykorzystany.",
                    )
                    return redirect("account_profile")

                # Save the new names and increase the change counter
                user = form.save(commit=False)
                user.name_change_count += 1
                user.save(
                    update_fields=[
                        "first_name",
                        "last_name",
                        "name_change_count",
                    ]
                )

                messages.success(request, "Dane konta zostały zapisane.")
                return redirect("account_profile")
    else:
        form = ProfileForm(instance=request.user)

    remaining_name_changes = request.user.remaining_name_changes

    # Disable personal name fields when the limit is reached
    if remaining_name_changes == 0:
        form.fields["first_name"].disabled = True
        form.fields["last_name"].disabled = True

    pseudonym = Pseudonym.objects.filter(
        assigned_to=request.user,
        accepted_at__isnull=False,
    ).first()

    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
            "pseudonym": pseudonym,
            "remaining_name_changes": remaining_name_changes,
        },
    )

# Delete an account or record a deletion request
@login_required
@require_POST
def delete_account(request):
    # Protect administrator accounts
    if request.user.is_staff or request.user.is_superuser:
        messages.error(request, "Nie można usunąć konta administratora.")
        return redirect("account_profile")

    # Require explicit confirmation from the form
    if request.POST.get("confirm_delete") != "yes":
        messages.error(request, "Potwierdź usunięcie konta.")
        return redirect("account_profile")

    # Verify the local account password
    password = request.POST.get("password", "")
    if not request.user.check_password(password):
        messages.error(request, "Nieprawidłowe hasło.")
        return redirect("account_profile")

    with transaction.atomic():
        # Lock the user while changing their account state
        user = User.objects.select_for_update().get(
            pk=request.user.pk,
            is_active=True,
        )

        has_bids = Bid.objects.filter(user=user).exists()

        if has_bids:
            # Keep bid history and notify administrators
            AccountDeletionRequest.objects.get_or_create(
                user=user,
                defaults={"had_bids": True},
            )
            user.is_active = False
            user.save(update_fields=["is_active"])
            result = "pending"
        else:
            try:
                # Use a savepoint in case another relation protects this user
                with transaction.atomic():
                    user.delete()
            except ProtectedError:
                # Keep the account for manual review if deletion is blocked
                AccountDeletionRequest.objects.get_or_create(
                    user=user,
                    defaults={"had_bids": False},
                )
                user.is_active = False
                user.save(update_fields=["is_active"])
                result = "pending"
            else:
                result = "deleted"

    # End the current session after the database transaction succeeds
    logout(request)

    if result == "deleted":
        return redirect("account_deleted")
    return redirect("account_deletion_pending")


# Show confirmation after deleting an account
@require_http_methods(["GET"])
def account_deleted(request):
    return render(request, "accounts/account_deleted.html")


# Show confirmation after receiving an account deletion request
@require_http_methods(["GET"])
def account_deletion_pending(request):
    return render(request, "accounts/account_deletion_pending.html")
