from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Auction, Bid
from accounts.models import Pseudonym


@transaction.atomic
def place_bid(auction_id, user, amount, public_name=None):

    # don't accept bids from unlogged users
    if user is None or not user.is_authenticated:
        raise ValidationError("Only logged users can plase bids")

    # this opration locks the database row corresponding to the given auction
    auction = Auction.objects.select_for_update().get(pk=auction_id)

    # don't accept bids after auction deadline
    if timezone.now() >= auction.ends_at:
        raise ValidationError("Auction has ended")

    # don't accept bids after auction is closed
    if auction.closed:
        raise ValidationError("This auction is already closed")

    new_bid = Bid(
        auction=auction,
        user=user,
        amount=amount,
    )

    # validate all model fields - prevents accepting invalid prices e.g. strings, NaN, infinity
    new_bid.full_clean()

    # reject the bids above the maximum 
    maximum_price = auction.maximum_price
    if new_bid.amount > maximum_price:
        raise ValidationError(f"Bid must be less or equal than the {maximum_price}")

    highest_bid = Bid.objects.filter(auction=auction).order_by("-amount").first()

    # Calculate the minimum acceptable bid
    if highest_bid is None:
        minimum_acceptable_bid = auction.starting_price
    else:
        minimum_acceptable_bid = highest_bid.amount + auction.minimum_increment

    # Reject bids below the minimum increment 
    # Except for the bid = max price
    if new_bid.amount < minimum_acceptable_bid and new_bid.amount != maximum_price:
        raise ValidationError(f"Bid must be at least {minimum_acceptable_bid} PLN.")

    # save new bid to the database
    new_bid.save()

    # update the pseudonym if needed
    if public_name is not None:
        if public_name not in ("real_name", "pseudonym"):
            raise ValidationError("Nieprawidłowy wybór widoczności.")

        if public_name == "pseudonym":
            has_pseudonym = Pseudonym.objects.filter(
                assigned_to=user,
                accepted_at__isnull=False,
            ).exists()

            if not has_pseudonym:
                raise ValidationError("Nie masz zaakceptowanego pseudonimu.")

            user.use_pseudonym = True
        else:
            user.use_pseudonym = False

        user.save(update_fields=["use_pseudonym"])

    # automatically close the auction when the new bid is a maximum price 
    if new_bid.amount == maximum_price:
        auction.closed = True
        auction.save(update_fields=["closed"])    

    return new_bid
