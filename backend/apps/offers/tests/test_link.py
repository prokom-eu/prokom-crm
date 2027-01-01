"""A customer opens the offer under a link, without an account (docs/07 §5)."""

from datetime import UTC, date, datetime, timedelta

import pytest

from apps.offers.application.commands import accept_offer, make_link, mark_sent, start_version
from apps.offers.application.errors import OfferNotSentError
from apps.offers.application.links import address_of, offer_under
from apps.offers.domain.states import OfferKind
from apps.offers.models import OfferLink
from apps.offers.tests.api import Panel
from apps.offers.tests.builders import approved, offer, saying, sent, typed, write
from apps.offers.tests.public import opened, token_in, token_of
from core.auth.tests.builders import NOW
from core.events.models import Event
from tests.company import as_, boss
from tests.work import why_won

pytestmark = pytest.mark.django_db


def test_every_sent_version_has_a_link_that_opens_the_offer() -> None:
    known = sent()

    shown = opened(token_of(known)).json()

    assert (shown["number"], shown["version"], shown["has_newer"]) == (known.number, 1, False)
    assert shown["variants"][0]["gross"] == "123.00"


def test_link_made_twice_is_one_link() -> None:
    known = approved()
    panel = Panel(boss())

    first, second = (panel.ask("post", f"/{known.pk}/versions/1/link", {}) for _ in range(2))
    mark_sent(as_(boss()), offer_id=known.pk, version=known.version)

    assert first.status_code == 200
    address = first.json()["address"]
    assert address == second.json()["address"] == address_of(known.versions.get())
    assert address.startswith("http://localhost:3000/oferta/")
    assert opened(token_in(address)).status_code == 200
    assert Event.objects.filter(type="offer.link.given").count() == 2
    assert OfferLink.objects.count() == 1


def test_quick_offer_has_a_link_only_after_it_goes_out() -> None:
    known = offer(kind=OfferKind.QUICK)
    write(boss(), known, saying(typed()))

    with pytest.raises(OfferNotSentError):
        make_link(as_(boss()), offer_id=known.pk, number=1)


def test_older_link_says_that_there_is_a_newer_offer_once_it_goes_out() -> None:
    known = sent()
    token = token_of(known)
    start_version(as_(boss()), offer_id=known.pk, version=3)
    assert opened(token).json()["has_newer"] is False

    mark_sent(as_(boss()), offer_id=known.pk, version=4)

    assert opened(token).json()["has_newer"] is True
    assert opened(token_of(known)).json()["version"] == 2


def test_link_lasts_to_the_end_of_the_last_day_and_then_says_whom_to_call() -> None:
    known = sent(valid_until=date(2027, 1, 28))
    version = known.versions.get()
    assert version.valid_until.isoformat() == "2027-01-28"
    token = token_of(known)

    # The last minute of that day in Poland, and the first one of the next.
    last = datetime(2027, 1, 28, 22, 59, tzinfo=UTC)
    assert offer_under(token, now=last).page.number == known.number
    answer = opened(token, at=last + timedelta(minutes=1))

    assert (answer.status_code, answer.json()["code"]) == (410, "offer_link_expired")
    assert answer.json()["valid_until"] == "2027-01-28"
    assert {"phone", "email"} <= answer.json().keys()
    assert known.number not in answer.content.decode()


def test_customer_still_sees_the_offer_that_they_have_taken() -> None:
    known = sent()
    accept_offer(as_(boss()), offer_id=known.pk, version=3, reason_id=why_won())

    assert opened(token_of(known)).status_code == 200


def test_link_of_a_replaced_key_is_not_shown_and_still_opens(settings: object) -> None:
    known = sent()
    token = token_of(known)
    settings.SECRET_KEY = "another-key-for-this-test"  # type: ignore[attr-defined]

    assert address_of(known.versions.get()) == ""
    assert offer_under(token, now=NOW).page.number == known.number
    assert OfferLink.objects.count() == 1
