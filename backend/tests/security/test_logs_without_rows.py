"""An error of the database names the rule that was broken, never the refused values (docs/09 §2)."""

import io
import logging
import time

import pytest
import structlog
from django.db import IntegrityError, transaction

from core.auth.models import StaffUser
from core.auth.tests.builders import staff
from core.log_masking import mask_personal_data


@pytest.mark.django_db
def test_row_refused_by_the_database_stays_out_of_the_logs(monkeypatch: pytest.MonkeyPatch) -> None:
    """Postgres puts the whole row into the message of the error, twice for a chained one."""
    output = io.StringIO()
    handler = logging.getHandlerByName("console")
    assert isinstance(handler, logging.StreamHandler)
    monkeypatch.setattr(handler, "stream", output)
    staff("jan@example.test")

    try:
        with transaction.atomic():
            StaffUser.objects.create(email="anna@example.test", full_name="Tajne\nNazwisko")
            StaffUser.objects.update(role=None)
    except IntegrityError:
        structlog.get_logger("x").exception("zapis się nie udał")

    logged = output.getvalue()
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
        (
            'violates "x"\nDETAIL:  Failing row (A\nThe above exception was Hurt, 12.50).',
            'violates "x"\nDETAIL: [dane z bazy]',
        ),
        (
            "refused: Failing row contains (Hurt, 12.50).",
            "refused: Failing row contains [dane z bazy]",
        ),
        (
            'invalid input syntax for type numeric: "Hurt "12,50"\n\nTraceback',
            "invalid input syntax for type numeric: [dane z bazy]\n\nTraceback",
        ),
        ('value "123456789012" is out of range', "value [dane z bazy] is out of range"),
        (
            'null value in column "net" of relation "a"',
            'null value in column "net" of relation "a"',
        ),
        ('File "a.py", line 5, in save', 'File "a.py", line 5, in save'),
    ],
)
def test_values_from_a_message_of_the_database_are_cut_out(text: str, kept: str) -> None:
    assert mask_personal_data(None, "error", {"exception": text}) == {"exception": kept}


def test_long_text_does_not_stop_the_program() -> None:
    texts = ("DETAIL:" + "\n" * 100_000, "\n | " * 50_000, 'value "' * 20_000)
    start = time.perf_counter()

    for text in texts:
        mask_personal_data(None, "error", {"exception": text})

    assert time.perf_counter() - start < 2
