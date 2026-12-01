
from django.shortcuts import render

from auctions.catalog import (
    get_auction_catalog,
    get_catalog_filters,
)


HOME_AUCTION_LIMIT = 6


def home(request):
    # Read filters from the request
    status, sort = get_catalog_filters(request)

    # Fetch auctions using the shared catalog logic
    auctions = get_auction_catalog(
        status=status,
        sort=sort,
    )

    # Count all matching auctions before limiting the homepage
    auction_count = auctions.count()

    # Show a compact selection on the homepage
    featured_auctions = auctions[:HOME_AUCTION_LIMIT]

    return render(
        request,
        "home.html",
        {
            "auctions": featured_auctions,
            "auction_count": auction_count,
            "selected_status": status,
            "selected_sort": sort,
        },
    )


def privacy_policy(request):
    # Display the privacy policy page
    return render(
        request,
        "privacy_policy.html",
    )