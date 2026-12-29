import io
import logging
from collections.abc import Iterator
from dataclasses import dataclass

import pytest
import structlog
from django.db import IntegrityError, transaction
from django.utils.functional import lazystr

from config import celery_app
from core.auth.models import StaffUser
from core.auth.tests.builders import staff
from core.log_masking import mask_personal_data


@pytest.mark.parametrize(
    ("text", "masked"),
    [
        ("mail do jan.testowy@example.com", "mail do [e-mail]"),
        ("tel. +48 600 100 200", "tel. [telefon]"),
        ("tel. 600-100-200.", "tel. [telefon]."),
        ("tel. 600100200", "tel. [telefon]"),
        ("jan%40example.com", "[e-mail]"),
        ("jan%2Btag%40example.com", "[e-mail]"),
        ("tel=%2B48600100200", "tel=[telefon]"),
        ("48600100200", "[telefon]"),
        ("600.100.200", "[telefon]"),
        ("600/100/200", "[telefon]"),
        ("600\u00a0100\u00a0200", "[telefon]"),
        ("600  100  200", "[telefon]"),
        ("600\u2011100\u2011200", "[telefon]"),
        ("(18) 267 12 34", "([telefon]"),
        ("+48 (600) 100-200", "[telefon]"),
        ("+49 1512 3456789", "[telefon]"),
        ("phone_600100200", "phone_[telefon]"),
        ("600%20100%20200", "[telefon]"),
        ("q=600+100+200", "q=[telefon]"),
        ("tel%3A600100200", "tel%3A[telefon]"),
        ("%20600100200", "%20[telefon]"),
        ("jan%2540example.com", "[e-mail]"),
        ("tel-600100200", "tel-[telefon]"),
        ("600100200-dom", "[telefon]-dom"),
        ("tel600100200", "tel[telefon]"),
        ("018 267 12 34", "[telefon]"),
        ("18.267.12.34", "[telefon]"),
        ("192.168.1.10", "192.168.1.10"),
        ("2026-12-27T18:18:47.708691Z", "2026-12-27T18:18:47.708691Z"),
        ("192.168.100.200", "192.168.100.200"),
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


@dataclass
class Contact:
    email: str


@pytest.mark.parametrize(
    "value",
    [
        ValueError("a@example.com 600100200"),
        b"a@example.com 600100200",
        Contact("a@example.com 600100200"),
        lazystr("a@example.com 600100200"),
        {"a@example.com": 1, ("600100200", "x"): 2},
        600100200,
        48600100200,
    ],
    ids=lambda value: type(value).__name__,
)
def test_value_of_any_type_is_masked_in_the_output(value: object, log_output: io.StringIO) -> None:
    structlog.get_logger("test").warning("bad", value=value)

    output = log_output.getvalue()
    assert "bad" in output
    assert "a@example.com" not in output
    assert "600100200" not in output


def test_key_of_the_event_is_masked_too() -> None:
    assert mask_personal_data(None, "info", {"a@example.com": "x"}) == {"[e-mail]": "x"}


def test_ordinary_values_keep_their_type() -> None:
    event = {"count": 12, "ok": True, "ratio": 0.5, "nothing": None}

    assert mask_personal_data(None, "info", dict(event)) == event


def test_celery_worker_logs_are_masked_too(
    monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> None:
    """By default the worker replaces the root handler with its own, which masks nothing."""
    monkeypatch.setattr(celery_app.log, "already_setup", False)
    celery_app.log.setup_logging_subsystem()
    output: io.StringIO = request.getfixturevalue("log_output")

    logging.getLogger("celery.app.trace").error("Task raised: %s", "a@example.com 600100200")

    assert "[e-mail] [telefon]" in output.getvalue()
    assert len(logging.getLogger().handlers) == 1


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


def test_question_about_a_breached_password_does_not_reach_the_logs(
    log_output: io.StringIO,
) -> None:
    """The address of the question holds a part of the digest of the password."""
    logging.getLogger("httpx").info("HTTP Request: GET https://example.test/range/5BAA6")

    assert log_output.getvalue() == ""


@pytest.mark.django_db
def test_row_refused_by_the_database_stays_out_of_the_logs(log_output: io.StringIO) -> None:
    """Postgres puts the whole row into the message of the error, twice for a chained one."""
    staff("jan@example.test")

    try:
        with transaction.atomic():
            StaffUser.objects.create(email="anna@example.test", full_name="Tajne\nNazwisko")
            StaffUser.objects.update(role=None)
    except IntegrityError:
        structlog.get_logger("x").exception("zapis się nie udał")

    logged = log_output.getvalue()
    assert "IntegrityError" in logged
    assert "constraint" in logged
    assert "[dane z bazy]" in logged
    for secret in ("Tajne", "Nazwisko", "jan@example.test"):
        assert secret not in logged


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        (
            'violates "x"\nDETAIL:  Failing row (Hurt,\n12.50).\n\n'
            "The above exception was the direct cause of the following exception:\n\nTraceback",
            'violates "x"\nDETAIL: [dane z bazy]\n\n'
            "The above exception was the direct cause of the following exception:\n\nTraceback",
        ),
        (
            "bad syntax\nLINE 1: INSERT INTO a VALUES ('Hurt')\n   ^",
            "bad syntax\nLINE 1: [dane z bazy]",
        ),
        ("Error('x\\nDETAIL:  Key (net)=(12.50)')", "Error('x\\nDETAIL: [dane z bazy]"),
        ('File "a.py", line 5, in save', 'File "a.py", line 5, in save'),
    ],
)
def test_values_from_a_message_of_the_database_are_cut_out(text: str, kept: str) -> None:
    assert mask_personal_data(None, "error", {"exception": text}) == {"exception": kept}
