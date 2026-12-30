import pytest

from core.domain.text import plain_text


@pytest.mark.parametrize(
    ("written", "plain"),
    [
        ("  Łódź\u2013Śródmieście  ", "lodz srodmiescie"),
        ("Router AX-3000 (Wi-Fi 6)", "router ax 3000 wi fi 6"),
        ("---", ""),
    ],
)
def test_two_ways_of_writing_give_one_text(written: str, plain: str) -> None:
    assert plain_text(written) == plain
