"""A link opens one offer, for a time, and gives nothing of ours (KA 1-3 of step 1.16)."""

from typing import Any

import pytest

from apps.offers.application import errors
from apps.offers.application.commands import make_link, mark_sent, start_version
from apps.offers.application.dto import CostsData
from apps.offers.application.links import address_of
from apps.offers.models import Offer, OfferLink
from apps.offers.tests.api import Panel
from apps.offers.tests.builders import (
    approved,
    offer_in,
    saying,
    sent,
    typed,
    waiting,
    write,
    written,
)
from apps.offers.tests.public import opened, token_of
from core.domain.lines import BusinessLine
from core.modules.tests.builders import turn
from tests.company import ANNA, as_, boss, customer
from tests.goods import pln
from tests.work import give_customer, led_by

pytestmark = pytest.mark.django_db
# The whole answer. A new name needs a decision of Krystian (docs/15).
ALLOWED = {
    "": {
        *("number", "version", "has_newer", "brand", "layout", "basis", "valid_until", "intro"),
        *("terms", "cheaper_way", "buyer_name", "issuer_name", "has_summary", "has_how_to_order"),
        *("variants", "company"),
    },
    "variants": {"name", "lines", "net", "vat", "gross", "by_rate"},
    "lines": {
        *("name", "description", "parameters", "unit", "vat_rate", "quantity", "unit_price"),
        *("discount_percent", "value"),
    },
    "parameters": {"name", "value"},
    "by_rate": {"vat_rate", "net", "vat", "gross"},
    "company": {"name", "phone", "email"},
}
SECRETS = ("123.45", "26.55", "17.70", "21.51", "Hurtownia Tajna", "Rabat tajny", "Po południu")


def offer_for(name: str) -> Offer:
    buyer = customer(name, BusinessLine.BUSINESS, person=ANNA, how_to_talk="Po południu")
    case = led_by(boss(), BusinessLine.BUSINESS)
    give_customer(case.pk, buyer.pk)
    known = offer_in(case.pk)
    costs = CostsData(purchase_net=pln("123.45"), supplier="Hurtownia Tajna", note="Rabat tajny")
    write(boss(), known, saying(typed(f"Kamera dla {name}", price="150.00", costs=costs)))
    mark_sent(as_(boss()), offer_id=known.pk, version=2)
    return known


def names_in(answer: Any, place: str = "") -> dict[str, set[str]]:
    if isinstance(answer, list):
        return {key: names for one in answer for key, names in names_in(one, place).items()}
    if not isinstance(answer, dict):
        return {}
    found = {place: set(answer)}
    for name, inner in answer.items():
        found |= names_in(inner, name)
    return found


def test_answer_holds_only_what_somebody_has_agreed_to_show() -> None:
    answer = opened(token_of(offer_for("Karczma Ćwiczebna")))

    shown = names_in(answer.json())
    assert shown == {place: ALLOWED[place] for place in shown}
    assert {"", "variants", "lines", "company"} <= shown.keys()
    text = answer.content.decode()
    assert "150.00" in text
    assert not [one for one in (*SECRETS, ANNA.last_name, ANNA.email) if one in text]


def test_token_of_one_customer_opens_nothing_of_another() -> None:
    first, second = offer_for("Karczma Ćwiczebna"), offer_for("Pensjonat Zmyślony")

    one, other = (opened(token_of(known)) for known in (first, second))

    assert "Karczma" in one.content.decode()
    assert "Karczma" not in other.content.decode()
    assert "Pensjonat" not in one.content.decode()


def test_guessing_finds_nothing_and_soon_has_to_wait() -> None:
    known = sent()
    token = token_of(known)
    guesses = (token[:-1], token.swapcase(), str(known.pk), str(OfferLink.objects.get().pk), "")
    for guess in guesses:
        answer = opened(guess)
        assert (answer.status_code, answer.json()["code"]) == (404, "offer_link_unknown")

    answers = [opened(f"zgaduje-{one}").status_code for one in range(40)]

    assert answers[0] == 404
    assert answers[-1] == 429
    # Neither another address nor somebody with the link pays for it.
    assert opened("zgaduje", address="203.0.113.8").status_code == 404
    assert opened(token).status_code == 200


def test_database_alone_does_not_give_the_token() -> None:
    known = sent()
    token = token_of(known)

    assert len(token) >= 43
    kept = OfferLink.objects.values().get()
    assert token not in str(kept)
    assert token not in repr(OfferLink.objects.get())


@pytest.mark.parametrize("prepared", [written, waiting])
def test_api_gives_no_link_before_the_approval(prepared: object) -> None:
    known = prepared()  # type: ignore[operator]  # why: one of two builders

    answer = Panel(boss()).ask("post", f"/{known.pk}/versions/1/link", {})

    assert (answer.status_code, answer.json()["code"]) == (409, "offer_not_approved")
    assert not OfferLink.objects.exists()


def test_change_after_the_approval_closes_the_link_until_the_next_one() -> None:
    known = approved()
    make_link(as_(boss()), offer_id=known.pk, number=1)
    token = token_of(known)
    assert opened(token).status_code == 200

    write(boss(), known, saying(typed("Nowa pozycja", price="99.00")))
    answer = opened(token)

    assert (answer.status_code, answer.json()["code"]) == (410, "offer_link_closed")
    assert "99.00" not in answer.content.decode()
    refused = Panel(boss()).ask("post", f"/{known.pk}/versions/1/link", {})
    assert refused.json()["code"] == "offer_not_approved"


def test_next_version_has_no_link_before_its_own_approval() -> None:
    known = sent()
    start_version(as_(boss()), offer_id=known.pk, version=3)

    with pytest.raises(errors.OfferNotApprovedError):
        make_link(as_(boss()), offer_id=known.pk, number=2)
    assert address_of(known.versions.get(number=2)) == ""


def test_person_who_does_not_see_the_customer_gets_no_link_to_their_page() -> None:
    known = offer_for("Karczma Ćwiczebna")
    turn("customers", on=False)

    with pytest.raises(errors.OfferLinkHiddenError):
        make_link(as_(boss()), offer_id=known.pk, number=1)


def test_address_with_the_token_stays_out_of_our_answers() -> None:
    answer = opened(token_of(sent()))

    assert answer["Cache-Control"] == "no-store"
    assert answer["X-Robots-Tag"] == "noindex, nofollow"
    assert answer["Referrer-Policy"] == "no-referrer"
