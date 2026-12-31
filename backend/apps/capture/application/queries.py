from datetime import datetime, timedelta
from uuid import UUID

from django.db.models import QuerySet

from apps.capture.application.dto import DraftFile, DraftPage, DraftRow
from apps.capture.domain.draft import DraftState, what_is_missing
from apps.capture.models import Draft
from apps.capture.permissions import CAPTURE_OVERSEE, CAPTURE_USE, DRAFT, MODULE
from apps.customers.application.recognising import recognise
from core.auth.models import StaffUser
from core.domain.ids import ObjectRef
from core.files.application.reading import files_of_seen
from core.modules.application.queries import is_on
from core.permissions.application.access import require_permission
from core.permissions.application.records import get_visible, visible
from core.permissions.application.team import PossibleOwner, people_who

# Nobody finishes more at once; `has_more` tells the screen to say so.
MOST = 100
_FORGOTTEN_AFTER = timedelta(days=3)


def drafts_to_finish(user: StaffUser) -> DraftPage:
    """The list "Do uzupełnienia": where a customer waits first, then the oldest."""
    require_permission(user, CAPTURE_USE)
    return _page(user, _open().filter(holder=user))


def forgotten_drafts(user: StaffUser, *, now: datetime) -> DraftPage:
    """Older than three days, whoever has them: a customer may still be waiting."""
    require_permission(user, CAPTURE_OVERSEE)
    return _page(user, _open().filter(captured_at__lt=now - _FORGOTTEN_AFTER))


def draft_card(user: StaffUser, draft_id: UUID) -> DraftRow:
    """Also a closed one, and one that this person has written and somebody else finishes."""
    require_permission(user, CAPTURE_USE)
    [row] = _rows(user, [get_visible(user, _with_people(), draft_id)])
    return row


def possible_holders(user: StaffUser) -> list[PossibleOwner]:
    require_permission(user, CAPTURE_USE)
    return who_can_finish()


def who_can_finish() -> list[PossibleOwner]:
    """The same people on the list and in the action, or a draft would wait for nobody."""
    able = people_who(CAPTURE_USE)
    team = StaffUser.objects.in_bulk([one.id for one in able])
    return [one for one in able if is_on(MODULE.code, team[one.id])]


def who_still_holds(draft_id: UUID, person: UUID) -> QuerySet[StaffUser]:
    """Nobody, when the draft has gone further or is closed since then."""
    held = Draft.objects.filter(pk=draft_id, holder=person, state=DraftState.OPEN)
    return StaffUser.objects.filter(pk__in=held.values("holder"))


def draft_that_became(made: ObjectRef) -> UUID | None:
    """For a reaction, so it names no draft to anybody."""
    found = Draft.objects.filter(result_kind=made.kind, result_id=made.id)
    return found.values_list("pk", flat=True).first()


def _page(user: StaffUser, drafts: QuerySet[Draft]) -> DraftPage:
    order = ("-waits_today", "captured_at", "id")
    found = list(visible(user, drafts).order_by(*order)[: MOST + 1])
    return DraftPage(tuple(_rows(user, found[:MOST])), has_more=len(found) > MOST)


def _open() -> QuerySet[Draft]:
    return _with_people().filter(state=DraftState.OPEN)


def _with_people() -> QuerySet[Draft]:
    return Draft.objects.select_related("author", "holder")


def _rows(user: StaffUser, drafts: list[Draft]) -> list[DraftRow]:
    found = recognise(user, [(one.phone, one.text) for one in drafts])
    files = files_of_seen(DRAFT, [one.pk for one in drafts])
    return [
        DraftRow(
            id=draft.pk,
            version=draft.version,
            state=DraftState(draft.state),
            text=draft.text,
            phone=draft.phone,
            waits_today=draft.waits_today,
            captured_at=draft.captured_at,
            author_id=draft.author_id,
            author_name=draft.author.full_name,
            holder_id=draft.holder_id,
            holder_name=draft.holder.full_name,
            reason=draft.reason,
            result=ObjectRef(draft.result_kind, draft.result_id) if draft.result_id else None,
            files=tuple(
                DraftFile(file.pk, file.name, file.media_type) for file in files.get(draft.pk, [])
            ),
            missing=what_is_missing(
                draft.text, has_contact=bool(known.numbers.nips or known.numbers.phones)
            ),
            nips=known.numbers.nips,
            phones=known.numbers.phones,
            customers=known.customers,
        )
        for draft, known in zip(drafts, found, strict=True)
    ]
