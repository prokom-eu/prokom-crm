"""The offer as a customer opens it: no account, only the link."""

from datetime import datetime
from typing import Any

import time_machine
from django.test import Client

from apps.offers.application.links import address_of
from apps.offers.models import Offer
from core.auth.tests.builders import NOW

ADDRESS = "/api/public/v1/offer"


def token_in(address: str) -> str:
    return address.rsplit("/", maxsplit=1)[-1]


def token_of(offer: Offer) -> str:
    """Of the newest version."""
    return token_in(address_of(offer.versions.order_by("-number")[0]))


def opened(token: str, *, at: datetime = NOW, address: str = "203.0.113.7") -> Any:
    with time_machine.travel(at, tick=False):
        return Client(REMOTE_ADDR=address).get(ADDRESS, headers={"X-Offer-Token": token})
