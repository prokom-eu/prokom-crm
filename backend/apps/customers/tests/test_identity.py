"""How we recognise that two entries mean the same customer (docs/06 §1)."""

import pytest

from apps.customers.domain.identity import (
    Email,
    InvalidEmailError,
    InvalidNipError,
    InvalidPhoneError,
    InvalidRegonError,
    Nip,
    Phone,
    Regon,
    name_key,
)
from core.domain.errors import DomainError


@pytest.mark.parametrize("text", ["123-456-32-18", "1234563218", " 123 456 32 18 ", "PL1234563218"])
def test_nip_is_kept_without_dashes(text: str) -> None:
    assert Nip(text).value == "1234563218"


@pytest.mark.parametrize(
    "text",
    [
        "1234563219",
        "123456321",
        "12345632181",
        "",
        "abc",
        # The control number would be 10, so nobody has such a NIP.
        "1234567890",
        "0000000000",
        "".join(chr(0xFF10 + int(digit)) for digit in "1234563218"),
    ],
)
def test_nip_with_a_wrong_control_number_is_refused(text: str) -> None:
    with pytest.raises(InvalidNipError):
        Nip(text)


@pytest.mark.parametrize("text", ["123456785", "123-456-785", "12345678512347"])
def test_regon_has_nine_or_fourteen_digits(text: str) -> None:
    assert Regon(text).value == text.replace("-", "")


@pytest.mark.parametrize("text", ["123456786", "12345678512348", "12345678", "", "000000000"])
def test_wrong_regon_is_refused(text: str) -> None:
    with pytest.raises(InvalidRegonError):
        Regon(text)


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        ("600 000 000", "+48600000000"),
        ("600-000-000", "+48600000000"),
        ("(18) 267 00 00", "+48182670000"),
        ("+48 600 000 000", "+48600000000"),
        ("0048600000000", "+48600000000"),
        ("48600000000", "+48600000000"),
        ("+421 2 1234 5678", "+421212345678"),
    ],
)
def test_phone_is_kept_with_the_country(text: str, kept: str) -> None:
    assert Phone(text).value == kept


@pytest.mark.parametrize(
    "text",
    ["", "12345", "600 000 00a", "+0600000000", "+4860000000", "1234567890123456", "000000000"],
)
def test_text_that_is_not_a_phone_is_refused(text: str) -> None:
    with pytest.raises(InvalidPhoneError):
        Phone(text)


def test_email_is_kept_in_small_letters_without_spaces() -> None:
    assert Email("  Recepcja@Przyklad.PL ").value == "recepcja@przyklad.pl"


@pytest.mark.parametrize(
    "text",
    [
        "",
        "recepcja",
        "a@b",
        "a b@przyklad.pl",
        "a@@przyklad.pl",
        "@przyklad.pl",
        "a@.pl",
        "a@przyklad.pl\nBcc: x@przyklad.pl",
        "a" * 250 + "@przyklad.pl",
        "a@przyklad.pl?bcc=x%40przyklad.pl",
        "a%40przyklad.pl?bcc=x&x=@przyklad.pl",
    ],
)
def test_text_that_is_not_an_email_is_refused(text: str) -> None:
    with pytest.raises(InvalidEmailError):
        Email(text)


@pytest.mark.parametrize(
    "error", [InvalidNipError, InvalidRegonError, InvalidPhoneError, InvalidEmailError]
)
def test_refusal_does_not_repeat_what_was_given(error: type[DomainError]) -> None:
    """The text of an error reaches the logs, and this is personal data."""
    assert error().details == {}


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Karczma Watra", "KARCZMA  WATRA"),
        ("Hotel Halny Sp. z o.o.", "Hotel Halny spółka z ograniczoną odpowiedzialnością"),
        ("Hotel Halny Sp. z o.o.", "Hotel Halny sp z oo"),
        ("Żródło S.A.", "Zrodlo"),
        ("Łąka, Kowalski i Nowak sp. j.", "Laka Kowalski i Nowak"),
        ("„Turnia” s.c.", "Turnia"),
        ("P.P.H.U. Turnia", "Turnia"),
    ],
)
def test_names_of_the_same_company_have_one_key(one: str, other: str) -> None:
    assert name_key(one) == name_key(other) != ""


def test_different_names_have_different_keys() -> None:
    assert name_key("Hotel Halny") != name_key("Hotel Halny 2")
    assert name_key("Sklep Sawa") != name_key("Sklep")


@pytest.mark.parametrize("text", ["", " ", "Sp. z o.o.", "---"])
def test_name_that_says_nothing_has_no_key(text: str) -> None:
    """Otherwise every such card would look like a copy of every other one."""
    assert name_key(text) == ""


def test_key_of_a_long_name_fits_the_column() -> None:
    assert len(name_key("\N{LATIN SMALL LIGATURE FFI}" * 300)) == 300
