"""One question to every module that this person works with (docs/05 §9)."""

from collections.abc import Iterator
from dataclasses import dataclass

from core.auth.models import StaffUser
from core.domain.ids import ObjectRef
from core.modules.application.queries import modules_on
from core.permissions.application.access import has_permission
from core.permissions.application.records import visible
from core.search.registry import SearchSource, search_sources

# why: one letter fits almost everything and makes the database read whole tables.
SHORTEST = 2
# why: a pasted mail is not a question, and each of its words would cost the database a comparison.
LONGEST = 200
FROM_ONE_SOURCE = 5


@dataclass(frozen=True, slots=True)
class Hit:
    record: ObjectRef
    title: str
    detail: str = ""


class ForeignRecordsError(TypeError):
    """The source gave records of another kind, so the rule of the wrong records would decide."""


class SourceCutsTooEarlyError(ValueError):
    """A limit before the rights would hide good hits behind records this person may not see."""


def search(user: StaffUser, text: str) -> list[Hit]:
    wanted = text.strip()
    if len(wanted) < SHORTEST:
        return []
    active = modules_on(user)
    return [
        hit
        for source in search_sources
        if source.module in active and has_permission(user, source.view)
        for hit in _hits(user, source, wanted)
    ]


def _hits(user: StaffUser, source: SearchSource, wanted: str) -> Iterator[Hit]:
    found = source.find(wanted)
    if found.model is not source.model:
        raise ForeignRecordsError(source.kind)
    # why: Django would notice it only for people whose rights narrow the query, not for the owner.
    if found.query.is_sliced:
        raise SourceCutsTooEarlyError(source.kind)
    for record in visible(user, found)[:FROM_ONE_SOURCE]:
        yield Hit(ObjectRef(source.kind, record.pk), source.title(record), source.detail(record))
