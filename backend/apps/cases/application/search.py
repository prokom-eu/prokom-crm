"""What the bar at the top finds here (docs/22)."""

from typing import Any

from django.db.models import F, QuerySet, Value
from django.db.models.functions import Concat

from apps.cases.models import Case
from apps.cases.permissions import CASES_VIEW, MODULE
from core.search.application.fitting import fitting
from core.search.registry import SearchSource


def _find(text: str) -> QuerySet[Any]:
    """By the title or the number. Of equally good ones first those that are still open."""
    found = fitting(Case.objects.all(), Concat("title", Value(" "), "number"), text)
    return found.order_by("-fit", F("closed_at").desc(nulls_first=True), "-id")


SOURCE = SearchSource(
    kind="case",
    model=Case,
    module=MODULE.code,
    view=CASES_VIEW,
    find=_find,
    title=lambda case: case.title,
    detail=lambda case: case.number,
)
