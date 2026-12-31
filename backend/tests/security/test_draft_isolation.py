"""A draft of two other people does not exist for this person (docs/21 §2, step 1.7)."""

from collections.abc import Callable
from dataclasses import replace
from datetime import time
from functools import partial
from io import BytesIO
from uuid import UUID

import pytest

from apps.capture.application import commands, queries
from apps.capture.application.dto import AsCase, AsCustomer, DraftData
from apps.capture.application.errors import ResultTurnedOffError
from apps.capture.application.reminders import change_reminder_hour, reminder_hour_of
from apps.capture.domain.draft import DraftState
from apps.capture.domain.reminders import USUAL_HOUR
from apps.capture.models import Draft
from apps.capture.tests.builders import AS_CASE, AS_CUSTOMER, CAMERAS, as_task, draft_of
from core.actions.application.context import Context
from core.actions.registry import registry
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW, staff
from core.domain.ids import ObjectRef, new_id
from core.domain.lines import BusinessLine
from core.events.models import Event
from core.files.application.adding import add_file
from core.files.application.reading import open_file
from core.modules.tests.builders import turn
from core.permissions.application.access import AccessDeniedError
from core.permissions.application.records import RecordDeniedError
from core.permissions.roles import Role
from tests.company import ANNA, as_, boss, customer, seller
from tests.work import start_data

pytestmark = pytest.mark.django_db
OLA, EWA = "ola@example.test", "ewa@example.test"
PHOTO = partial(BytesIO, b"\xff\xd8\xff" + b"0" * 20)

ON_A_DRAFT: dict[str, Callable[[Context, UUID], object]] = {
    "capture.change": lambda ctx, pk: commands.change_draft(
        ctx, draft_id=pk, version=1, draft=DraftData(text="Podmienione")
    ),
    "capture.finish": lambda ctx, pk: commands.finish_draft(
        ctx, draft_id=pk, version=1, into=AS_CUSTOMER
    ),
    "capture.hand_over": lambda ctx, pk: commands.hand_over(
        ctx, draft_id=pk, holder_id=ctx.require_person().pk
    ),
    "capture.remind": lambda ctx, pk: commands.remind(ctx, draft_id=pk),
    "capture.reopen": lambda ctx, pk: commands.reopen_draft(ctx, draft_id=pk),
    "capture.reject": lambda ctx, pk: commands.reject_draft(
        ctx, draft_id=pk, version=1, reason="Bo tak"
    ),
}
QUERIES: dict[str, Callable[[StaffUser, UUID], object]] = {
    "draft_card": queries.draft_card,
    "drafts_to_finish": lambda user, _pk: queries.drafts_to_finish(user),
    "forgotten_drafts": lambda user, _pk: queries.forgotten_drafts(user, now=NOW),
    "possible_holders": lambda user, _pk: queries.possible_holders(user),
}


def test_every_action_is_in_the_table() -> None:
    names = {one.info.name for one in registry if one.info.name.startswith("capture.")}

    assert names == {*ON_A_DRAFT, "capture.save"}


@pytest.mark.parametrize("action", ON_A_DRAFT.values(), ids=ON_A_DRAFT)
def test_colleague_changes_neither_a_draft_of_others_nor_one_that_is_not_there(
    action: Callable[[Context, UUID], object],
) -> None:
    draft, ola = draft_of(seller()), seller(email=OLA)
    events = Event.objects.count()

    for pk in (draft.pk, new_id()):
        with pytest.raises(RecordDeniedError):
            action(as_(ola), pk)

    draft.refresh_from_db()
    assert (draft.text, draft.version) == (CAMERAS.text, 1)
    assert Event.objects.count() == events


def photo_of(draft: Draft) -> UUID:
    owner = ObjectRef("draft", draft.pk)
    added: UUID = add_file(as_(draft.author), owner=owner, name="szafa.jpg", content=PHOTO())
    return added


def test_colleague_sees_neither_the_draft_nor_its_photo() -> None:
    anna, ola = seller(), seller(email=OLA)
    draft = draft_of(anna)
    photo = photo_of(draft)

    with pytest.raises(RecordDeniedError):
        queries.draft_card(ola, draft.pk)
    with pytest.raises(RecordDeniedError):
        open_file(ola, photo)
    with pytest.raises(RecordDeniedError):
        add_file(as_(ola), owner=ObjectRef("draft", draft.pk), name="a.jpg", content=PHOTO())
    assert queries.drafts_to_finish(ola).drafts == ()


def test_whoever_gave_away_a_draft_they_had_not_written_sees_it_no_more() -> None:
    anna, ola, ewa = seller(), seller(email=OLA), seller(email=EWA)
    draft = draft_of(anna)
    photo = photo_of(draft)
    commands.hand_over(as_(anna), draft_id=draft.pk, holder_id=ola.pk)
    assert open_file(ola, photo)

    commands.hand_over(as_(ola), draft_id=draft.pk, holder_id=ewa.pk)

    with pytest.raises(RecordDeniedError):
        queries.draft_card(ola, draft.pk)
    with pytest.raises(RecordDeniedError):
        open_file(ola, photo)
    assert queries.draft_card(ewa, draft.pk)
    assert open_file(ewa, photo)


def test_owner_of_the_system_opens_every_draft() -> None:
    assert queries.draft_card(boss(), draft_of(seller()).pk)


def test_customer_of_another_line_is_not_named_by_their_phone() -> None:
    customer(person=ANNA)
    outsider = seller(BusinessLine.SHOPS, email=OLA)

    row = queries.draft_card(outsider, draft_of(outsider).pk)

    assert row.phones == ("+48600000000",)
    assert row.customers == ()


@pytest.mark.parametrize("ask", QUERIES.values(), ids=QUERIES)
def test_nobody_reads_drafts_without_the_right(ask: Callable[[StaffUser, UUID], object]) -> None:
    draft = draft_of(boss())

    with pytest.raises(AccessDeniedError):
        ask(staff(role=Role.SHOP), draft.pk)


@pytest.mark.parametrize(
    ("module", "into"),
    [
        ("customers", AS_CUSTOMER),
        ("cases", AS_CASE),
        ("customers", replace(AS_CASE, new_customer=AS_CUSTOMER)),
    ],
)
def test_draft_is_not_a_way_into_a_module_that_is_off(
    module: str, into: AsCustomer | AsCase
) -> None:
    start_data()
    draft = draft_of(boss())
    turn(module, on=False)

    with pytest.raises(ResultTurnedOffError):
        commands.finish_draft(as_(boss()), draft_id=draft.pk, version=1, into=into)

    draft.refresh_from_db()
    assert draft.state == DraftState.OPEN


def test_draft_is_not_a_way_into_tasks_that_are_off() -> None:
    draft = draft_of(boss())
    turn("tasks", on=False, user=boss())

    with pytest.raises(ResultTurnedOffError):
        commands.finish_draft(as_(boss()), draft_id=draft.pk, version=1, into=as_task(boss()))

    draft.refresh_from_db()
    assert draft.state == DraftState.OPEN


def test_draft_is_not_a_way_into_another_line() -> None:
    start_data()
    outsider = seller(BusinessLine.SHOPS, email=OLA)
    draft = draft_of(outsider)

    with pytest.raises(RecordDeniedError):
        commands.finish_draft(as_(outsider), draft_id=draft.pk, version=1, into=AS_CASE)


def test_everybody_has_their_own_hour_of_reminders() -> None:
    anna, ola = seller(), seller(email=OLA)

    change_reminder_hour(ola, time(9))

    assert reminder_hour_of(anna) == USUAL_HOUR
    at_the_desk = staff("lada@example.test", role=Role.SHOP)
    for ask in (reminder_hour_of, partial(change_reminder_hour, at=time(9))):
        with pytest.raises(AccessDeniedError):
            ask(at_the_desk)


def test_nobody_saves_a_draft_without_the_right() -> None:
    with pytest.raises(AccessDeniedError):
        commands.save_draft(as_(staff(role=Role.SHOP)), draft=CAMERAS)
    assert not Draft.objects.exists()
