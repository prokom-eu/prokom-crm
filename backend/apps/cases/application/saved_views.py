"""Filters kept under a name. It is not an action: it concerns nothing but the person's own screen,
so it leaves no trace in the event log."""

from dataclasses import dataclass
from uuid import UUID

from django.db import transaction

from apps.cases.application.errors import TooManySavedViewsError
from apps.cases.domain.progress import CaseState
from apps.cases.domain.screen import CaseLayout, CaseWhose
from apps.cases.models import SavedView
from apps.cases.permissions import CASES_VIEW
from core.auth.application.locking import lock_as_seen
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.permissions.application.access import require_permission

MOST_VIEWS = 12


@dataclass(frozen=True, slots=True, kw_only=True)
class ViewData:
    layout: CaseLayout
    line: BusinessLine | None
    whose: CaseWhose
    state: CaseState


@dataclass(frozen=True, slots=True)
class ViewOnScreen:
    id: UUID
    name: str
    layout: CaseLayout
    line: BusinessLine | None
    whose: CaseWhose
    state: CaseState


def saved_views(user: StaffUser) -> list[ViewOnScreen]:
    require_permission(user, CASES_VIEW)
    return [
        ViewOnScreen(
            one.pk,
            one.name,
            CaseLayout(one.layout),
            BusinessLine(one.line) if one.line else None,
            CaseWhose(one.whose),
            CaseState(one.state),
        )
        for one in SavedView.objects.filter(user=user).order_by("name")
    ]


@transaction.atomic
def save_view(user: StaffUser, name: str, view: ViewData) -> None:
    """The same name, in any letters, replaces, so saving twice leaves one view."""
    require_permission(user, CASES_VIEW)
    # why: two windows saving at once would both see room for the last view.
    lock_as_seen(user)
    others = SavedView.objects.filter(user=user).exclude(name__iexact=name)
    if others.count() >= MOST_VIEWS:
        raise TooManySavedViewsError
    SavedView.objects.update_or_create(
        user=user,
        name__iexact=name,
        defaults={
            "name": name,
            "layout": view.layout,
            "line": view.line or "",
            "whose": view.whose,
            "state": view.state,
        },
    )


def remove_view(user: StaffUser, view_id: UUID) -> None:
    """Already gone, or somebody else's: nothing happens, and nothing says which of the two."""
    require_permission(user, CASES_VIEW)
    SavedView.objects.filter(user=user, pk=view_id).delete()
