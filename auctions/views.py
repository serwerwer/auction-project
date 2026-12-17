from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import ValidationError
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .forms import BidForm
from .models import Auction, Bid
from .services import place_bid


@require_http_methods(["GET", "POST"])
def auction_detail_and_bid(request, auction_id):

    auction = get_object_or_404(Auction, pk=auction_id)

    # bidding is blocked when auction is closed of post deadline
    bidding_blocked = auction.closed or auction.ends_at <= timezone.now()

    # handle POST request
    if request.method == "POST":
        if bidding_blocked:
            return HttpResponseForbidden("Licytacja została zakończona.")

        if not request.user.is_authenticated:
            return redirect_to_login(
                request.get_full_path(),
                login_url=reverse("account_login"),
            )

        form = BidForm(request.POST)
        if form.is_valid():
            try:
                place_bid(
                    auction_id=auction_id,
                    user=request.user,
                    amount=form.cleaned_data["amount"],
                    public_name=form.cleaned_data["public_name"],
                )

            except ValidationError as error:
                form.add_error(None, ";".join(error.messages))
            else:
                return redirect("auctions:detail", auction_id=auction.id)

    # Handle GET requests
    else:
        form = BidForm()

    # Retrive bidding history
    bids = (
        Bid.objects.filter(auction=auction)
        .select_related("user", "user__auction_pseudonym")
        .order_by("-amount", "-created_at")
    )
    highest_bid = bids.first()

    current_price = (
        highest_bid.amount if highest_bid is not None else auction.starting_price
    )
    minimum_increment = auction.minimum_increment
    maximum_price = auction.maximum_price

    if highest_bid is None:
        minimum_bid = auction.starting_price
    else:
        minimum_bid = min(highest_bid.amount + minimum_increment, maximum_price)

    # Set the minimum acceptable bid for frontend validation
    # The effect: this will prevent the pop-up to show when the submitted value is to small or to big
    form.fields["amount"].widget.attrs["min"] = minimum_bid
    form.fields["amount"].widget.attrs["max"] = maximum_price
    form.fields["amount"].widget.attrs["placeholder"] = "Wpisz kwotę"
    form.fields["amount"].widget.attrs["aria-label"] = "Kwota oferty"

    # render the HTML response
    return render(
        request,
        "auctions/auction_detail.html",
        {
            "auction": auction,
            "form": form,
            "bids": bids,
            "current_price": current_price,
            "minimum_increment": minimum_increment,
            "bidding_blocked": bidding_blocked,
            "minimum_bid": minimum_bid,
            "maximum_price": maximum_price,
        },
    )
