import pytest

from apps.capture.domain.draft import Missing, what_is_missing


@pytest.mark.parametrize(
    ("text", "has_contact", "missing"),
    [
        ("Chce kamery", True, ()),
        ("Chce kamery", False, (Missing.CONTACT,)),
        ("600 000 000", True, (Missing.NEED,)),
        ("", False, (Missing.NEED, Missing.CONTACT)),
        (" -- 12 ", False, (Missing.NEED, Missing.CONTACT)),
    ],
)
def test_draft_says_what_is_missing(
    text: str, has_contact: bool, missing: tuple[Missing, ...]
) -> None:
    assert what_is_missing(text, has_contact=has_contact) == missing
