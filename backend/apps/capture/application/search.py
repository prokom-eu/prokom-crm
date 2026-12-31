"""What the bar at the top finds here (docs/22)."""

from typing import Any

from django.db.models import Func, Q, QuerySet, TextField, Value
from django.db.models.functions import Concat, Left

from apps.capture.domain.draft import DraftState
from apps.capture.models import Draft
from apps.capture.permissions import CAPTURE_USE, DRAFT, MODULE
from core.search.application.fitting import fitting
from core.search.registry import SearchSource

_LONGEST_TITLE = 120
# why: a pasted mail would cost more than all the other drafts, and its beginning says enough.
_READ = Left("text", 500)
# Fewer digits fit dates and amounts.
_SHORTEST_PHONE = 6
_DIGITS = Func(
    Concat("phone", Value(" "), _READ),
    Value(r"\D"),
    Value(""),
    Value("g"),
    function="regexp_replace",
    output_field=TextField(),
)


def _find(text: str) -> QuerySet[Any]:
    """By the text, or by the phone however somebody typed it."""
    waiting = Draft.objects.filter(state=DraftState.OPEN)
    known = Q(pk__in=fitting(waiting, _READ, text).values("pk"))
    digits = "".join(sign for sign in text if sign.isascii() and sign.isdigit())
    if len(digits) >= _SHORTEST_PHONE and not any(sign.isalpha() for sign in text):
        known |= Q(digits__contains=digits)
    return waiting.alias(digits=_DIGITS).filter(known).select_related("holder").order_by("-id")


SOURCE = SearchSource(
    kind=DRAFT,
    model=Draft,
    module=MODULE.code,
    view=CAPTURE_USE,
    find=_find,
    title=lambda draft: draft.text[:_LONGEST_TITLE] or draft.phone,
    detail=lambda draft: draft.holder.full_name,
)
