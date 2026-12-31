"""The promised time of the first answer passes, and the owners learn about it (docs/06 §3)."""

from datetime import timedelta
from functools import partial

import pytest

from apps.cases.application.commands import miss_answer, note_answer, take_case
from apps.cases.application.errors import AnswerNotMissedError
from apps.cases.application.schedule import miss_answers
from apps.cases.models import Case
from apps.cases.permissions import CASES_EDIT
from apps.cases.tasks import watch_answers
from apps.cases.tests.builders import at, closed, led_by, new_case
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW, staff
from core.calendar.clock import FixedClock
from core.events.application.deliveries import deliver_due
from core.events.models import Event
from core.modules.tests.builders import turn
from core.notifications.models import Notification
from core.permissions.roles import Role
from tests.company import boss, customer, seller
from tests.parallel import at_the_same_moment

pytestmark = pytest.mark.django_db
MISSED = "case.answer_missed"
MINUTE = timedelta(minutes=1)


def watch(case: Case, late: timedelta = MINUTE) -> None:
    clock = FixedClock(case.answer_by + late)
    miss_answers(Context.for_schedule("cases.answers", granted={CASES_EDIT}, clock=clock))


def told(case: Case) -> list[tuple[StaffUser, str]]:
    deliver_due(FixedClock(case.answer_by + 2 * MINUTE))
    return [(one.recipient, one.text) for one in Notification.objects.order_by("id")]


def test_owners_learn_once_that_the_customer_has_waited_too_long() -> None:
    case = led_by(seller())

    watch(case, late=-MINUTE)
    assert told(case) == []
    watch(case)
    watch(case, late=5 * MINUTE)

    assert told(case) == [(boss(), f"Minął termin odpowiedzi w sprawie {case.number}.")]
    assert Event.objects.filter(type=MISSED, case_id=case.pk).count() == 1


def test_case_that_nobody_has_taken_is_watched_too() -> None:
    case = new_case()

    watch(case)

    assert len(told(case)) == 1


def test_only_active_owners_learn_and_without_a_word_about_the_customer() -> None:
    owner = boss()
    case = led_by(seller(), title="Kamery dla Zmyślonej", customer_id=customer().pk)
    gone = staff("dawny@example.test", role=Role.OWNER)
    StaffUser.objects.filter(pk=gone.pk).update(is_active=False)

    watch(case)

    [(person, text)] = told(case)
    assert person == owner
    assert "Zmyślon" not in text


def test_backlog_and_cases_written_down_too_late_do_not_flood_the_owners() -> None:
    old, late_from_the_start = new_case(), new_case()
    Case.objects.filter(pk=late_from_the_start.pk).update(answer_by=NOW - MINUTE)

    watch(old, late=timedelta(days=1, minutes=1))

    assert told(old) == []
    assert Event.objects.filter(type=MISSED).count() == 2


def test_nobody_is_late_when_the_module_is_off() -> None:
    case = new_case()
    turn("cases", on=False)

    watch(case)

    assert not Event.objects.filter(type=MISSED).exists()


def test_answered_and_closed_cases_are_quiet() -> None:
    person = seller()
    answered, done = led_by(person), closed(person)
    note_answer(at(answered.reported_at + MINUTE, person), case_id=answered.pk)

    watch(answered)
    watch(done)

    assert not Event.objects.filter(type=MISSED).exists()


def test_answer_given_before_the_message_goes_out_stops_it() -> None:
    person = seller()
    case = led_by(person)
    watch(case)
    note_answer(at(case.answer_by + MINUTE, person), case_id=case.pk)

    assert told(case) == []


def test_person_with_an_open_screen_does_not_lose_the_change() -> None:
    case = new_case()

    watch(case)

    after = Case.objects.get(pk=case.pk)
    assert after.version == case.version
    take_case(at(case.answer_by + MINUTE, seller()), case_id=case.pk)


def test_action_refuses_before_the_time_and_the_second_time() -> None:
    case = led_by(seller())
    late = at(case.answer_by, boss())

    with pytest.raises(AnswerNotMissedError):
        miss_answer(at(case.answer_by - MINUTE, boss()), case_id=case.pk)
    miss_answer(late, case_id=case.pk)
    with pytest.raises(AnswerNotMissedError):
        miss_answer(late, case_id=case.pk)


def test_broken_case_does_not_stop_the_others(monkeypatch: pytest.MonkeyPatch) -> None:
    broken, good = new_case(), new_case()

    def fails(ctx: Context, *, case_id: object) -> None:
        if case_id == broken.pk:
            raise RuntimeError
        miss_answer(ctx, case_id=good.pk)

    monkeypatch.setattr("apps.cases.application.schedule.miss_answer", fails)
    watch(good)

    assert [one.case_id for one in Event.objects.filter(type=MISSED)] == [good.pk]


def test_schedule_works_as_an_automation() -> None:
    case = new_case()
    # why: the case of the test comes from the future, and the task looks at the real clock.
    Case.objects.update(answer_by="2026-01-01T00:00:00Z")

    watch_answers()

    event = Event.objects.get(type=MISSED)
    assert (event.automation, event.case_id) == ("cases.answers", case.pk)


@pytest.mark.django_db(transaction=True)
def test_two_workers_tell_once() -> None:
    case = new_case()

    answers = at_the_same_moment(*[partial(watch, case)] * 2)

    assert not [one for one in answers if isinstance(one, Exception)]
    assert Event.objects.filter(type=MISSED).count() == 1
