"""A customer opens the offer under a link, without an account (docs/07 §5)."""

from datetime import UTC, date, datetime, timedelta

import pytest
import time_machine

from apps.offers.application.commands import (
    accept_offer,
    make_link,
    mark_sent,
    reject_offer,
    start_version,
)
from apps.offers.application.errors import (
    OfferLinkUnreadableError,
    OfferNotSentError,
    OfferOutdatedError,
    OfferRefusedError,
)
from apps.offers.application.links import address_of, offer_under
from apps.offers.domain.states import OfferKind
from apps.offers.models import OfferLink
from apps.offers.tests.api import Panel
from apps.offers.tests.builders import (
    approved,
    offer,
    offer_in,
    outdated,
    saying,
    sent,
    typed,
    write,
)
from apps.offers.tests.public import opened, token_in, token_of
from core.auth.tests.builders import NOW
from core.domain.lines import BusinessLine
from core.events.models import Event
from tests.company import as_, boss, customer
from tests.goods import TODAY
from tests.work import give_customer, led_by, why_won

pytestmark = pytest.mark.django_db


def test_every_sent_version_has_a_link_that_opens_the_offer() -> None:
    known = sent()

    shown = opened(token_of(known)).json()

    assert (shown["number"], shown["version"], shown["has_newer"]) == (known.number, 1, False)
    assert shown["variants"][0]["gross"] == "123.00"


def test_link_given_again_is_the_same_link() -> None:
    known = sent()

    with time_machine.travel(NOW, tick=False):
        panel = Panel(boss())
        first, second = (panel.ask("post", f"/{known.pk}/versions/1/link", {}) for _ in range(2))
        opening = opened(token_in(first.json()["address"]))

    assert first.status_code == 200
    address = first.json()["address"]
    assert address == second.json()["address"] == address_of(known.versions.get())
    assert address.startswith("http://localhost:3000/oferta/")
    assert opening.status_code == 200
    assert Event.objects.filter(type="offer.link.given").count() == 2
    assert OfferLink.objects.count() == 1


def test_version_sent_before_there_were_links_gets_one_when_asked() -> None:
    known = sent()
    OfferLink.objects.all().delete()

    address = make_link(as_(boss()), offer_id=known.pk, number=1)

    assert opened(token_in(address)).status_code == 200


@pytest.mark.parametrize("kind", OfferKind)
def test_offer_has_a_link_only_after_it_goes_out(kind: OfferKind) -> None:
    """Until then its price and its customer may still change."""
    known = offer(kind=kind) if kind is OfferKind.QUICK else approved()
    if kind is OfferKind.QUICK:
        write(boss(), known, saying(typed()))

    with pytest.raises(OfferNotSentError):
        make_link(as_(boss()), offer_id=known.pk, number=1)


def test_nobody_gives_a_link_that_opens_nothing_any_more() -> None:
    known = outdated()

    with pytest.raises(OfferOutdatedError):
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


def test_old_link_after_its_term_still_says_that_there_is_a_newer_offer() -> None:
    known = outdated()
    token = token_of(known)
    assert opened(token).json()["has_newer"] is False

    start_version(as_(boss()), offer_id=known.pk, version=known.version)
    write(boss(), known, saying(typed(), valid_until=TODAY))
    mark_sent(as_(boss()), offer_id=known.pk, version=known.version + 1)

    answer = opened(token).json()
    assert (answer["code"], answer["has_newer"]) == ("offer_link_expired", True)


def test_customer_does_not_hear_about_a_version_that_somebody_else_has_got() -> None:
    hotel, school = customer("Hotel (przykład)"), customer("Szkoła (przykład)")
    case = led_by(boss(), BusinessLine.BUSINESS)
    give_customer(case.pk, hotel.pk)
    known = offer_in(case.pk)
    write(boss(), known, saying(typed()))
    mark_sent(as_(boss()), offer_id=known.pk, version=2)
    token = token_of(known)
    give_customer(case.pk, school.pk)

    start_version(as_(boss()), offer_id=known.pk, version=3)
    mark_sent(as_(boss()), offer_id=known.pk, version=4)

    assert opened(token).json()["has_newer"] is False
    assert opened(token_of(known)).json()["buyer_name"] == "Szkoła (przykład)"


def test_customer_reads_that_we_know_they_have_taken_the_offer() -> None:
    known = sent()
    assert opened(token_of(known)).json()["is_accepted"] is False

    accept_offer(as_(boss()), offer_id=known.pk, version=3, reason_id=why_won())

    assert opened(token_of(known)).json()["is_accepted"] is True


def test_refused_offer_is_over_also_before_its_last_day() -> None:
    known = sent()
    reject_offer(as_(boss()), offer_id=known.pk, version=3)

    answer = opened(token_of(known))

    assert (answer.status_code, answer.json()["code"]) == (410, "offer_link_over")
    assert known.number not in answer.content.decode()


def test_refused_offer_stays_over_when_somebody_starts_a_new_version() -> None:
    known = sent()
    token = token_of(known)
    reject_offer(as_(boss()), offer_id=known.pk, version=3)

    start_version(as_(boss()), offer_id=known.pk, version=4)
    answer = opened(token)
    assert (answer.status_code, answer.json()["code"]) == (410, "offer_link_over")
    assert answer.json()["has_newer"] is False

    mark_sent(as_(boss()), offer_id=known.pk, version=5)
    assert opened(token).json()["has_newer"] is True
    assert opened(token_of(known)).status_code == 200


def test_refusal_of_one_customer_does_not_close_the_link_of_another() -> None:
    hotel, school = customer("Hotel (przykład)"), customer("Szkoła (przykład)")
    case = led_by(boss(), BusinessLine.BUSINESS)
    give_customer(case.pk, hotel.pk)
    known = offer_in(case.pk)
    write(boss(), known, saying(typed()))
    mark_sent(as_(boss()), offer_id=known.pk, version=2)
    token = token_of(known)
    give_customer(case.pk, school.pk)
    start_version(as_(boss()), offer_id=known.pk, version=3)
    mark_sent(as_(boss()), offer_id=known.pk, version=4)

    reject_offer(as_(boss()), offer_id=known.pk, version=5)

    assert opened(token).status_code == 200
    assert opened(token_of(known)).status_code == 410


def test_link_of_a_replaced_key_is_not_shown_and_still_opens(settings: object) -> None:
    known = sent()
    token = token_of(known)
    settings.SECRET_KEY = "another-key-for-this-test"  # type: ignore[attr-defined]

    assert address_of(known.versions.get()) == ""
    with pytest.raises(OfferLinkUnreadableError):
        make_link(as_(boss()), offer_id=known.pk, number=1)
    assert not Event.objects.filter(type="offer.link.given").exists()
    assert offer_under(token, now=NOW).page.number == known.number
    assert OfferLink.objects.count() == 1


def test_link_closed_by_a_refusal_is_not_given_again() -> None:
    known = sent()
    reject_offer(as_(boss()), offer_id=known.pk, version=3)

    with pytest.raises(OfferRefusedError):
        make_link(as_(boss()), offer_id=known.pk, number=1)
