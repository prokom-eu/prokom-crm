"""What the bar at the top finds here (docs/22)."""

from typing import Any

from django.db.models import QuerySet

from apps.capture.domain.draft import DraftState
from apps.capture.models import Draft
from apps.capture.permissions import CAPTURE_USE, DRAFT, MODULE
from core.search.application.fitting import fitting
from core.search.registry import SearchSource

_LONGEST_TITLE = 120


def _find(text: str) -> QuerySet[Any]:
    waiting = Draft.objects.filter(state=DraftState.OPEN).select_related("holder")
    return fitting(waiting, "text", text).order_by("-fit", "-id")


SOURCE = SearchSource(
    kind=DRAFT,
    model=Draft,
    module=MODULE.code,
    view=CAPTURE_USE,
    find=_find,
    title=lambda draft: draft.text[:_LONGEST_TITLE],
    detail=lambda draft: draft.holder.full_name,
)
