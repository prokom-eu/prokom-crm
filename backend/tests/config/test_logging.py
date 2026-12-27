import io
import logging
from collections.abc import Iterator

import pytest
import structlog

from core.log_masking import mask_personal_data


@pytest.mark.parametrize(
    ("text", "masked"),
    [
        ("mail do jan.testowy@example.com", "mail do [e-mail]"),
        ("tel. +48 600 100 200", "tel. [telefon]"),
        ("tel. 600-100-200.", "tel. [telefon]."),
        ("tel. 600100200", "tel. [telefon]"),
        ("oferta 2027/01/014", "oferta 2027/01/014"),
        ("id 0193f1a2-7b3c-7def-8123-600100200456", "id 0193f1a2-7b3c-7def-8123-600100200456"),
    ],
)
def test_masks_phone_and_email_in_a_log_field(text: str, masked: str) -> None:
    event = mask_personal_data(None, "info", {"event": text})

    assert event == {"event": masked}


def test_masks_values_nested_in_lists_and_dicts() -> None:
    event = mask_personal_data(
        None, "info", {"event": "x", "to": [{"mail": "a@example.com"}, ("600 100 200",)]}
    )

    assert event == {"event": "x", "to": [{"mail": "[e-mail]"}, ["[telefon]"]]}


@pytest.fixture
def log_output() -> Iterator[io.StringIO]:
    handler = logging.getHandlerByName("console")
    assert isinstance(handler, logging.StreamHandler)
    output = io.StringIO()
    previous = handler.setStream(output)
    yield output
    handler.setStream(previous or handler.stream)


@pytest.mark.parametrize("source", ["structlog", "stdlib"])
def test_personal_data_does_not_reach_the_log_output(source: str, log_output: io.StringIO) -> None:
    logger = structlog.get_logger("test") if source == "structlog" else logging.getLogger("test")

    try:
        raise ValueError("a@example.com")  # noqa: TRY301 why: the traceback itself is under test
    except ValueError:
        logger.exception("call 600 100 200")

    output = log_output.getvalue()
    assert "[telefon]" in output
    assert "[e-mail]" in output
    assert "a@example.com" not in output
    assert "600 100 200" not in output
