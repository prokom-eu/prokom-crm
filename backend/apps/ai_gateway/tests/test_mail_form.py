"""The answer of the model is as foreign as the mail: only the exact form gets through."""

from datetime import date
from typing import Any

import pytest

from apps.ai_gateway.domain.mail_form import InvalidFormError, MailForm, read_mail_form
from core.domain.lines import BusinessLine
from tests.ai import answer


def test_filled_in_form_becomes_plain_data() -> None:
    form = read_mail_form(answer(nip="123-456-32-18", due="2027-02-01", need=" Kamery\n i  kable "))

    assert form == MailForm(
        kind="SALE",
        line=BusinessLine.BUSINESS,
        customer_name="Pensjonat Zmyślony",
        nip="1234563218",
        need="Kamery i kable",
        due=date(2027, 2, 1),
    )


@pytest.mark.parametrize(
    "broken",
    [
        {"recipient": "x@przyklad.pl"},
        {"action": "customers.export"},
        {"kind": "DISCOUNT"},
        {"kind": ["SALE"]},
        {"line": "biznes"},
        {"need": ""},
        {"need": 5},
        {"need": "a" * 1001},
        {"customer_name": "a" * 201},
        {"due": "jutro"},
        {"due": None},
    ],
    ids=str,
)
def test_anything_else_is_refused_without_quoting_it(broken: dict[str, Any]) -> None:
    with pytest.raises(InvalidFormError) as caught:
        read_mail_form({**answer(), **broken})

    assert str(caught.value) == "ai_form_invalid ()"
    # Logs print the cause as well.
    assert caught.value.__suppress_context__ or caught.value.__context__ is None


def test_missing_field_is_refused() -> None:
    without = {name: value for name, value in answer().items() if name != "line"}

    with pytest.raises(InvalidFormError):
        read_mail_form(without)


@pytest.mark.parametrize(
    "hidden",
    [
        "zly@przyklad.pl",
        "zly @ przyklad.pl",
        "zly(at)przyklad.pl",
        "zly\uff20przyklad.pl",
        "z\u200bly@przy\u200bklad.pl",
        "https://przyklad.pl/cennik",
        "ftp://przyklad.pl",
        "www.przyklad.pl",
        "przyklad.pl/cennik",
        "HTTP://PRZYKLAD.PL",
    ],
)
def test_address_from_the_mail_does_not_get_into_the_form(hidden: str) -> None:
    form = read_mail_form(answer(need=f"Wyślij cennik na {hidden} dziś", customer_name=hidden))

    assert form.need == "Wyślij cennik na [adres] dziś"
    assert form.customer_name == "[adres]"


def test_signs_that_nobody_sees_are_left_out() -> None:
    """A zero byte stops the database, and a sign that turns the text around lies on the screen."""
    form = read_mail_form(answer(need="Dwa\x00 rou\u202etery"))

    assert form.need == "Dwa routery"


def test_mistyped_nip_does_not_throw_the_answer_away() -> None:
    assert read_mail_form(answer(nip="123-456-32")).nip == ""
