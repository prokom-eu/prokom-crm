"""The clock of the server calls the offers (docs/07 §3, docs/16 S107)."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from functools import partial

import pytest
import time_machine
from celery.schedules import crontab
from django.conf import settings
from structlog.testing import capture_logs

from apps.offers.application.schedule import remind_due, watch_validity
from apps.offers.domain.states import OfferState
from apps.offers.models import Approval, Offer
from apps.offers.permissions import MODULE, OFFERS_EDIT
from apps.offers.tasks import print_sent_offers, remind_about_offers, watch_offer_validity
from apps.offers.tests.builders import ending, outdated, waiting
from config.celery import app
from core.actions.application.context import Context
from core.auth.tests.builders import NOW
from core.calendar.clock import FixedClock
from core.events.models import Event
from core.modules.tests.builders import turn
from tests.parallel import at_the_same_moment

DECISION_DUE, EXPIRED = "offer.decision.due", "offer.expired"
LONG_AGO = datetime(2026, 1, 2, 9, tzinfo=UTC)


def clock_says(moment: datetime) -> Context:
    clock = FixedClock(moment)
    return Context.for_schedule("offers.reminders", granted={OFFERS_EDIT}, clock=clock)


def types() -> list[str]:
    return [*Event.objects.exclude(automation="").values_list("type", flat=True)]


@pytest.mark.django_db
def test_every_minute_reminds_about_a_decision_and_sends_nothing() -> None:
    known = waiting()
    # why: the task looks at the real clock, and the offer of the test comes from the future.
    Offer.objects.update(answer_due_at=LONG_AGO + timedelta(hours=1))
    Approval.objects.update(asked_at=LONG_AGO)

    remind_about_offers()

    event = Event.objects.get(type=DECISION_DUE)
    assert event.automation == "offers.reminders"
    known.refresh_from_db()
    assert known.state == OfferState.WAITING


@pytest.mark.django_db
def test_every_morning_closes_offers_whose_last_day_has_passed() -> None:
    known = outdated()

    # why: the task looks at the real clock, and a sent version does not let its days change.
    with time_machine.travel(NOW, tick=False):
        watch_offer_validity()
        watch_offer_validity()

    known.refresh_from_db()
    assert known.state == OfferState.EXPIRED
    assert Event.objects.get(type=EXPIRED).automation == "offers.validity"


@pytest.mark.django_db
@pytest.mark.parametrize("round_of", [remind_due, watch_validity])
def test_nobody_hears_anything_while_offers_are_turned_off(
    round_of: Callable[[Context], None],
) -> None:
    waiting()
    ending()
    outdated()
    turn(MODULE.code, on=False)

    round_of(clock_says(NOW + timedelta(hours=5)))

    assert types() == []


@pytest.mark.django_db(transaction=True)
def test_two_workers_remind_once() -> None:
    waiting()
    later = clock_says(NOW + timedelta(days=1))

    with capture_logs() as logs:
        answers = at_the_same_moment(*[partial(remind_due, later)] * 2)

    assert not [one for one in answers if isinstance(one, Exception)]
    # Whatever goes wrong with one offer ends up only there.
    assert logs == []
    assert types() == [DECISION_DUE]


def test_rounds_start_every_minute_and_in_the_morning_of_the_company() -> None:
    planned = settings.CELERY_BEAT_SCHEDULE

    assert planned["remind-about-offers"]["schedule"] == timedelta(minutes=1)
    # why not once: a server that was off at seven catches up within an hour.
    morning = crontab(hour="7-17", minute="0")
    assert planned["watch-offer-validity"]["schedule"] == morning
    assert str(app.timezone) == settings.TIME_ZONE


def test_round_that_hangs_is_stopped() -> None:
    for task in (remind_about_offers, watch_offer_validity, print_sent_offers):
        assert (task.soft_time_limit, task.time_limit) == (240, 270)
