"""Tasks, promises and comments of people (KA 1 and 5 of step 1.5)."""

from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

import pytest
from django.db import IntegrityError, transaction

from apps.tasks.application import commands, errors
from apps.tasks.application.dto import CUSTOMER, PromiseData, TaskData, about_case
from apps.tasks.application.queries import case_comments, my_work
from apps.tasks.models import Promise, Task
from apps.tasks.tests.builders import TOMORROW, comment_by, promise_of, task_for
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from core.domain.ids import ObjectRef, new_id
from core.domain.lines import BusinessLine
from core.events.models import Event
from core.permissions.application.records import RecordDeniedError
from tests.company import ANNA, MARIA, as_, customer, seller
from tests.work import led_by

pytestmark = pytest.mark.django_db


def broken(person: StaffUser, now: datetime) -> list[UUID]:
    return [one.id for one in my_work(person, now=now).broken_promises]


def test_promise_asks_for_attention_after_its_time() -> None:
    anna, ola = seller(), seller(email="ola@example.test")
    promise = promise_of(anna, led_by(anna).pk)

    assert broken(anna, TOMORROW - timedelta(minutes=1)) == []
    assert broken(anna, TOMORROW) == [promise.pk]
    assert broken(ola, TOMORROW) == []

    commands.keep_promise(as_(ola), promise_id=promise.pk)
    with pytest.raises(errors.PromiseKeptError):
        commands.keep_promise(as_(anna), promise_id=promise.pk)

    assert broken(anna, TOMORROW) == []
    promise.refresh_from_db()
    assert (promise.kept_by, promise.kept_at) == (ola, NOW)


def test_promise_is_made_to_a_customer() -> None:
    anna, hotel = seller(), customer()
    word = PromiseData(text="Oddzwonię w środę", promised_by=anna.pk, due_at=TOMORROW)

    given = commands.give_promise(as_(anna), promise=word, about=ObjectRef(CUSTOMER, hotel.pk))

    saved = Promise.objects.get(pk=given)
    assert (saved.customer_id, saved.case_id, saved.line) == (hotel.pk, None, "")


def test_word_is_given_to_a_person_of_this_customer() -> None:
    anna, hotel = seller(), customer(person=ANNA)
    stranger = customer("Watra (przykład)", person=MARIA).contacts.get().pk
    at_hotel, nobody = hotel.contacts.get().pk, led_by(anna).pk

    def give(contact: UUID, about: ObjectRef) -> UUID:
        word = PromiseData(
            text="Oddzwonię", promised_by=anna.pk, due_at=TOMORROW, contact_id=contact
        )
        given: UUID = commands.give_promise(as_(anna), promise=word, about=about)
        return given

    given = give(at_hotel, ObjectRef(CUSTOMER, hotel.pk))
    for wrong in (stranger, new_id()):
        with pytest.raises(errors.UnknownContactError):
            give(wrong, ObjectRef(CUSTOMER, hotel.pk))
    with pytest.raises(errors.UnknownContactError):
        give(at_hotel, about_case(nobody))

    saved = Promise.objects.get(pk=given)
    assert (saved.contact_id, saved.created_by) == (at_hotel, anna)


def test_mentions_have_an_end_and_name_only_colleagues() -> None:
    anna, ola = seller(), seller(email="ola@example.test")
    case = led_by(anna)

    comment = comment_by(anna, case.pk, ola.pk, ola.pk, new_id())
    with pytest.raises(errors.TooManyMentionedError):
        comment_by(anna, case.pk, *(new_id() for _ in range(21)))

    assert comment.mentioned == [ola.pk]


def test_deadline_in_a_mistyped_year_is_refused() -> None:
    anna = seller()

    with pytest.raises(errors.DeadlineTooFarError):
        commands.add_task(
            as_(anna),
            task=TaskData(
                title="Zadzwoń", assignee_id=anna.pk, due_at=NOW + timedelta(days=5 * 365 + 1)
            ),
        )


def test_comment_knows_its_author_source_customer_and_class() -> None:
    anna, hotel = seller(), customer()
    case = led_by(anna, customer_id=hotel.pk)

    comment = comment_by(anna, case.pk)

    assert (comment.author, comment.source, comment.data_class) == (anna, "PANEL", "confidential")
    assert (comment.case_id, comment.customer_id) == (case.pk, hotel.pk)
    assert [one.id for one in case_comments(anna, case.pk).comments] == [comment.pk]


def test_most_urgent_task_is_first_until_somebody_does_it() -> None:
    anna = seller()
    later, first = task_for(anna), task_for(anna, led_by(anna).pk)
    Task.objects.filter(pk=later.pk).update(due_at=TOMORROW + timedelta(days=1))

    assert [one.id for one in my_work(anna, now=NOW).tasks] == [first.pk, later.pk]
    commands.finish_task(as_(anna), task_id=first.pk)
    with pytest.raises(errors.TaskDoneError):
        commands.finish_task(as_(anna), task_id=first.pk)

    assert [one.id for one in my_work(anna, now=NOW).tasks] == [later.pk]
    first.refresh_from_db()
    assert (first.done_by, first.done_at) == (anna, NOW)


def test_changing_a_task() -> None:
    anna, ola = seller(), seller(email="ola@example.test")
    task = task_for(anna, led_by(anna).pk)
    wanted = TaskData(title="Wyślij  ofertę", assignee_id=ola.pk, due_at=TOMORROW)

    commands.change_task(as_(anna), task_id=task.pk, version=1, task=wanted)
    with pytest.raises(errors.TaskChangedError):
        commands.change_task(as_(anna), task_id=task.pk, version=1, task=wanted)
    with pytest.raises(errors.TaskUnchangedError):
        commands.change_task(as_(anna), task_id=task.pk, version=2, task=wanted)

    task.refresh_from_db()
    assert (task.title, task.assignee) == ("Wyślij ofertę", ola)
    commands.finish_task(as_(ola), task_id=task.pk)
    task.refresh_from_db()
    assert task.version == 3


def test_late_task_can_be_renamed_but_not_moved_to_the_past() -> None:
    anna = seller()
    task = task_for(anna)
    past = NOW - timedelta(days=1)
    Task.objects.filter(pk=task.pk).update(due_at=past)

    commands.change_task(
        as_(anna),
        task_id=task.pk,
        version=1,
        task=TaskData(title="Inaczej", assignee_id=anna.pk, due_at=past),
    )
    with pytest.raises(errors.DeadlineInThePastError):
        commands.change_task(
            as_(anna),
            task_id=task.pk,
            version=2,
            task=TaskData(title="Inaczej", assignee_id=anna.pk, due_at=NOW),
        )


@pytest.mark.parametrize(
    ("title", "error"),
    [
        (" \0", errors.TextMissingError),
        ("\u200b", errors.TextMissingError),
        ("a" * 301, errors.TextTooLongError),
    ],
)
def test_task_says_something_short(title: str, error: type[Exception]) -> None:
    with pytest.raises(error):
        task_for(seller(), title=title)


def test_task_goes_only_to_somebody_who_sees_the_case() -> None:
    anna, shop = seller(), seller(BusinessLine.SHOPS, email="sklep@example.test")
    about = about_case(led_by(anna).pk)

    for stranger in (shop.pk, new_id()):
        with pytest.raises(errors.PersonWithoutAccessError):
            commands.add_task(
                as_(anna),
                task=TaskData(title="Zadzwoń", assignee_id=stranger, due_at=TOMORROW),
                about=about,
            )


def test_nobody_without_the_case_gets_an_old_task_or_a_word_in_it() -> None:
    anna, shop = seller(), seller(BusinessLine.SHOPS, email="sklep@example.test")
    case = led_by(anna)
    task = task_for(anna, case.pk)

    with pytest.raises(errors.PersonWithoutAccessError):
        commands.change_task(
            as_(anna),
            task_id=task.pk,
            version=1,
            task=TaskData(title="Zadzwoń", assignee_id=shop.pk, due_at=TOMORROW),
        )
    with pytest.raises(errors.PersonWithoutAccessError):
        commands.give_promise(
            as_(anna),
            promise=PromiseData(text="Oddzwonię", promised_by=shop.pk, due_at=TOMORROW),
            about=about_case(case.pk),
        )


@pytest.mark.parametrize("broken", [{"line": ""}, {"subject_id": None}, {"subject_kind": ""}])
def test_database_knows_where_a_row_belongs(broken: dict[str, Any]) -> None:
    anna = seller()
    task = task_for(anna, led_by(anna).pk)

    with pytest.raises(IntegrityError), transaction.atomic():
        Task.objects.filter(pk=task.pk).update(**broken)


def test_task_goes_only_to_somebody_who_sees_the_customer() -> None:
    anna, shop = seller(), seller(BusinessLine.SHOPS, email="sklep@example.test")

    with pytest.raises(errors.PersonWithoutAccessError):
        commands.add_task(
            as_(anna),
            task=TaskData(title="Zadzwoń", assignee_id=shop.pk, due_at=TOMORROW),
            about=ObjectRef(CUSTOMER, customer().pk),
        )


def test_task_is_about_something_that_is_there() -> None:
    anna = seller()
    task = TaskData(title="Zadzwoń", assignee_id=anna.pk, due_at=TOMORROW)

    with pytest.raises(RecordDeniedError):
        commands.add_task(as_(anna), task=task, about=about_case(new_id()))
    with pytest.raises(errors.UnknownSubjectError):
        commands.add_task(as_(anna), task=task, about=ObjectRef("invoice", new_id()))


def test_database_knows_who_finished() -> None:
    anna = seller()
    task, promise = task_for(anna), promise_of(anna, led_by(anna).pk)

    with pytest.raises(IntegrityError), transaction.atomic():
        Task.objects.filter(pk=task.pk).update(done_at=NOW)
    with pytest.raises(IntegrityError), transaction.atomic():
        Promise.objects.filter(pk=promise.pk).update(kept_at=NOW)


def test_task_added_by_mistake_disappears_and_the_log_keeps_it() -> None:
    anna = seller()
    task = task_for(anna)

    commands.withdraw_task(as_(anna), task_id=task.pk)

    assert not Task.objects.exists()
    assert list(Event.objects.order_by("id").values_list("type", "subject_id")) == [
        ("task.added", task.pk),
        ("task.withdrawn", task.pk),
    ]


def test_only_a_fresh_task_of_the_same_person_is_withdrawn() -> None:
    anna, ola = seller(), seller(email="ola@example.test")
    case = led_by(anna).pk
    fresh, done = task_for(anna, case), task_for(anna, case)
    commands.finish_task(as_(ola), task_id=done.pk)

    for person, task in ((ola, fresh), (anna, done)):
        with pytest.raises(errors.TaskNotNewError):
            commands.withdraw_task(as_(person), task_id=task.pk)

    assert Task.objects.count() == 2


def test_task_is_withdrawn_only_right_after_it_was_added() -> None:
    anna = seller()
    old, fresh = task_for(anna), task_for(anna)
    Task.objects.filter(pk=old.pk).update(created_at=NOW - timedelta(minutes=10, seconds=1))
    Task.objects.filter(pk=fresh.pk).update(created_at=NOW - timedelta(minutes=10))

    with pytest.raises(errors.TaskNotNewError):
        commands.withdraw_task(as_(anna), task_id=old.pk)
    commands.withdraw_task(as_(anna), task_id=fresh.pk)

    assert [*Task.objects.all()] == [old]
    withdrawn = Event.objects.get(type="task.withdrawn")
    assert withdrawn.payload["before"]["assignee_id"] == str(anna.pk)
