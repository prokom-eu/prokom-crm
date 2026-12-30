"""An EAN with a mistake is marked and never lost (step 1.12, KA 2)."""

import pytest

from apps.catalog.domain.ean import Ean


@pytest.mark.parametrize(
    ("typed", "kept"),
    [
        ("5901234123457", "5901234123457"),
        (" 590-1234 123457 ", "5901234123457"),
        ("96385074", "0000096385074"),
        ("036000291452", "0036000291452"),
        ("05901234123457", "5901234123457"),
    ],
)
def test_every_way_of_writing_gives_thirteen_digits(typed: str, kept: str) -> None:
    ean = Ean.read(typed)

    assert (ean.value, ean.is_valid) == (kept, True)


@pytest.mark.parametrize(
    ("typed", "kept"),
    [
        ("5901234123458", "5901234123458"),
        ("590123412345", "590123412345"),
        ("15901234123454", "15901234123454"),
        ("brak", "brak"),
        ("0000000000000", "0000000000000"),
        ("00000000", "00000000"),
        ("٥٩٠١٢٣٤١٢٣٤٥٧", "٥٩٠١٢٣٤١٢٣٤٥٧"),
    ],
)
def test_wrong_one_stays_as_it_was_typed_and_is_marked(typed: str, kept: str) -> None:
    ean = Ean.read(typed)

    assert (ean.value, ean.is_valid) == (kept, False)


def test_product_without_an_ean_has_no_mistake() -> None:
    assert (Ean.read("  ").value, Ean.read("").is_valid) == ("", True)
