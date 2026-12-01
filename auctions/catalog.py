
from django.db.models import (
    BooleanField,
    Case,
    DecimalField,
    F,
    Max,
    Prefetch,
    Q,
    Value,
    When,
)

from django.db.models.functions import Coalesce
from django.utils import timezone

from .models import Auction, AuctionPhoto


VALID_STATUSES = {"all", "active", "closed"}

VALID_SORTS = {
    "ending",
    "price_asc",
    "price_desc",
}


def get_auction_catalog(status="all", sort="ending"):
    # Normalizing unsupported filter values
    if status not in VALID_STATUSES:
        status = "all"

    if sort not in VALID_SORTS:
        sort = "ending"

    now = timezone.now()

    # Pre-loading main photographs to avoid repeated queries
    main_photos = AuctionPhoto.objects.filter(
        is_main=True
    ).order_by("pk")

    auctions = (
        Auction.objects.annotate(
            highest_bid=Max("bid__amount")
        )
        .annotate(
            current_price=Coalesce(
                F("highest_bid"),
                F("starting_price"),
                output_field=DecimalField(
                    max_digits=9,
                    decimal_places=2,
                ),
            ),
            is_active=Case(
                When(
                    closed=False,
                    ends_at__gt=now,
                    then=Value(True),
                ),
                default=Value(False),
                output_field=BooleanField(),
            ),
        )
        .prefetch_related(
            Prefetch(
                "auctionphoto_set",
                queryset=main_photos,
                to_attr="catalog_main_photos",
            )
        )
    )

    # Auction status filtering
    if status == "active":
        auctions = auctions.filter(
            closed=False,
            ends_at__gt=now,
        )

    elif status == "closed":
        auctions = auctions.filter(
            Q(closed=True) | Q(ends_at__lte=now)
        )

    # Catalog sorting
    if sort == "price_asc":
        auctions = auctions.order_by(
            "current_price",
            "ends_at",
            "pk",
        )

    elif sort == "price_desc":
        auctions = auctions.order_by(
            "-current_price",
            "ends_at",
            "pk",
        )

    else:
        auctions = auctions.order_by(
            "ends_at",
            "pk",
        )

    return auctions


def get_catalog_filters(request):
    # Read catalog preferences from URL query parameters
    status = request.GET.get("status", "all")
    sort = request.GET.get("sort", "ending")

    if status not in VALID_STATUSES:
        status = "all"

    if sort not in VALID_SORTS:
        sort = "ending"

    return status, sort