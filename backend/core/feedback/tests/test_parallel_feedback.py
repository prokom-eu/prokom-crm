from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import connections

from core.actions.application.context import Context
from core.auth.tests.builders import CLOCK, staff
from core.feedback.application import commands
from core.feedback.application.commands import TooMuchFeedbackError, send_feedback
from core.feedback.models import Feedback

pytestmark = pytest.mark.django_db(transaction=True)
AT_ONCE = 4


def test_limit_cannot_be_passed_by_sending_many_at_once(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(commands, "MOST_IN_AN_HOUR", 1)
    anna = staff()
    start = Barrier(AT_ONCE)

    def send(number: int) -> bool:
        try:
            ctx = Context.for_person(anna, clock=CLOCK, idempotency_key=f"k{number}")
            start.wait(3)
            send_feedback(ctx, screen="/klienci", text="Za małe litery")
        except TooMuchFeedbackError:
            return False
        finally:
            connections.close_all()
        return True

    with ThreadPoolExecutor(AT_ONCE) as pool:
        sent = list(pool.map(send, range(AT_ONCE)))

    assert sent.count(True) == 1
    assert Feedback.objects.count() == 1
