"""A draft becomes a customer, a case or a task through the actions of their apps (KA 3)."""

from dataclasses import replace
from datetime import timedelta
from uuid import UUID

import pytest
from django.db import IntegrityError, transaction

from apps.capture.application import errors
from apps.capture.application.commands import change_draft, finish_draft, reject_draft
from apps.capture.application.dto import AsCase, AsCustomer, AsTask, DraftData
from apps.capture.application.queries import drafts_to_finish
from apps.capture.domain.draft import DraftState
from apps.capture.models import Draft
from apps.capture.tests.builders import AS_CASE, AS_CUSTOMER, CAMERAS, as_task, draft_of
from apps.cases.application.dto import NextStep
from apps.tasks.application.commands import add_task, withdraw_task
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW, staff
from core.domain.ids import ObjectRef, new_id
from core.events.models import Event
from core.permissions.application.records import RecordDeniedError
from core.permissions.roles import Role
from tests.company import NIP, as_, customer, seller
from tests.events import deliver_twice
from tests.work import all_cases, start_data

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _processes_of_cases() -> None:
    start_data()


def finished(person: StaffUser, into: AsCustomer | AsCase | AsTask) -> Draft:
    draft = draft_of(person)
    finish_draft(as_(person), draft_id=draft.pk, version=1, into=into)
    draft.refresh_from_db()
    return draft


def events() -> list[str]:
    return [*Event.objects.order_by("id").values_list("type", flat=True)]


@pytest.mark.parametrize(
    ("into", "kind", "acted"),
    [
        (AS_CUSTOMER, "customer", ["customer.created"]),
        (AS_CASE, "case", ["case.created"]),
        (replace(AS_CASE, new_customer=AS_CUSTOMER), "case", ["customer.created", "case.created"]),
    ],
)
def test_finishing_calls_the_actions_of_other_apps_and_remembers_the_result(
    into: AsCustomer | AsCase | AsTask, kind: str, acted: list[str]
) -> None:
    anna = seller()

    draft = finished(anna, into)

    assert (draft.state, draft.result_kind) == (DraftState.FINISHED, kind)
    assert (draft.closed_by, draft.closed_at) == (anna, NOW)
    assert events() == ["draft.saved", *acted, "draft.finished"]
    last = Event.objects.get(type="draft.finished")
    assert last.payload["after"] == {"result_kind": kind, "result_id": str(draft.result_id)}
    made = Event.objects.get(type=acted[-1])
    assert (made.subject_kind, made.subject_id) == (kind, draft.result_id)
    # One change, so the log can be read from one end to the other.
    assert last.correlation_id == made.correlation_id


def test_task_is_a_result_too_also_for_somebody_else() -> None:
    anna, ola = seller(), seller(email="ola@example.test")

    draft = finished(anna, as_task(ola))

    assert draft.result_kind == "task"
    assert events() == ["draft.saved", "task.added", "draft.finished"]


def test_case_counts_the_time_from_when_the_customer_asked() -> None:
    anna, asked = seller(), NOW - timedelta(days=1)
    draft = draft_of(anna, replace(CAMERAS, captured_at=asked))

    finish_draft(as_(anna), draft_id=draft.pk, version=1, into=AS_CASE)

    assert all_cases() == [(None, asked, None)]


def test_new_customer_belongs_to_the_case_and_to_whoever_finishes() -> None:
    anna = seller()
    call = NextStep("Oddzwoń", NOW + timedelta(days=1))

    finished(anna, replace(AS_CASE, new_customer=AS_CUSTOMER, owner_id=anna.pk, next_step=call))

    created = Event.objects.get(type="customer.created")
    assert created.payload["after"]["owner_id"] == str(anna.pk)
    assert all_cases() == [(created.subject_id, NOW, anna.pk)]


def test_second_click_makes_no_second_customer() -> None:
    anna = seller()
    draft = draft_of(anna)

    results = [
        finish_draft(as_(anna, "k1"), draft_id=draft.pk, version=1, into=AS_CUSTOMER)
        for _ in range(2)
    ]

    assert results[0] == results[1]
    assert events().count("customer.created") == 1
    with pytest.raises(errors.DraftClosedError):
        finish_draft(as_(anna, "k2"), draft_id=draft.pk, version=2, into=AS_CUSTOMER)


def test_refused_customer_leaves_the_draft_open() -> None:
    anna = seller()
    draft = draft_of(anna)
    wrong = replace(AS_CUSTOMER, card=replace(AS_CUSTOMER.card, nip="1234563219"))

    with pytest.raises(Exception, match="invalid_nip"):
        finish_draft(as_(anna), draft_id=draft.pk, version=1, into=wrong)

    draft.refresh_from_db()
    assert draft.state == DraftState.OPEN
    assert events() == ["draft.saved"]


def test_refused_case_leaves_no_half_done_customer() -> None:
    anna = seller()
    draft = draft_of(anna)
    untitled = replace(AS_CASE, case=replace(AS_CASE.case, title=" "), new_customer=AS_CUSTOMER)

    with pytest.raises(Exception, match="case_title_missing"):
        finish_draft(as_(anna), draft_id=draft.pk, version=1, into=untitled)

    assert events() == ["draft.saved"]


def test_case_has_one_customer_a_known_one_or_a_new_one() -> None:
    anna, known = seller(), customer(nip=NIP)
    both = replace(
        AS_CASE,
        case=replace(AS_CASE.case, customer_id=known.pk),
        new_customer=AS_CUSTOMER,
    )

    with pytest.raises(errors.TwoCustomersError):
        finished(anna, both)


def test_finishing_needs_the_rights_to_what_it_makes() -> None:
    anna = seller()

    with pytest.raises(RecordDeniedError):
        finished(anna, replace(as_task(anna), about=ObjectRef("case", new_id())))


def test_old_screen_does_not_finish_what_has_just_changed() -> None:
    anna = seller()
    draft = draft_of(anna)
    change_draft(as_(anna), draft_id=draft.pk, version=1, draft=DraftData(text="Dziesięć kamer"))

    with pytest.raises(errors.DraftChangedError):
        finish_draft(as_(anna), draft_id=draft.pk, version=1, into=AS_CUSTOMER)


def test_rejected_draft_is_not_finished() -> None:
    anna = seller()
    draft = draft_of(anna)
    reject_draft(as_(anna), draft_id=draft.pk, version=1, reason="Pomyłka")

    with pytest.raises(errors.DraftClosedError):
        finish_draft(as_(anna), draft_id=draft.pk, version=2, into=AS_CUSTOMER)


@pytest.mark.parametrize(
    "broken",
    [
        {"result_id": None},
        {"result_kind": ""},
        {"closed_at": None},
        {"reason": "Pomyłka"},
        {"state": DraftState.REJECTED, "reason": "Pomyłka"},
        {"state": DraftState.OPEN, "closed_at": None, "closed_by": None},
    ],
)
def test_database_itself_keeps_a_finished_draft_whole(broken: dict[str, object]) -> None:
    draft = finished(seller(), AS_CUSTOMER)

    with pytest.raises(IntegrityError), transaction.atomic():
        Draft.objects.filter(pk=draft.pk).update(**broken)


def test_whoever_only_sells_at_the_desk_finishes_nothing() -> None:
    draft = draft_of(seller())

    with pytest.raises(Exception, match="access_denied"):
        finish_draft(
            as_(staff("lada@example.test", role=Role.SHOP)),
            draft_id=draft.pk,
            version=1,
            into=AS_CUSTOMER,
        )


def test_withdrawn_task_gives_the_draft_back() -> None:
    anna = seller()
    draft = finished(anna, as_task(anna))
    assert draft.result_id

    withdraw_task(as_(anna), task_id=draft.result_id)
    deliver_twice()

    draft.refresh_from_db()
    assert (draft.state, draft.holder) == (DraftState.OPEN, anna)
    assert events()[-2:] == ["task.withdrawn", "draft.reopened"]
    assert drafts_to_finish(anna).drafts[0].id == draft.pk


def test_withdrawn_task_that_was_no_draft_opens_nothing() -> None:
    anna = seller()
    draft = finished(anna, as_task(anna))

    other: UUID = add_task(as_(anna), task=as_task(anna).task)
    withdraw_task(as_(anna), task_id=other)
    deliver_twice()

    draft.refresh_from_db()
    assert draft.state == DraftState.FINISHED
