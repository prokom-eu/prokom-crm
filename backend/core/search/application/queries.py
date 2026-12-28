"""One question to every module that this person works with (docs/05 §9)."""

from collections.abc import Iterator
from dataclasses import dataclass

from core.auth.models import StaffUser
from core.domain.ids import ObjectRef
from core.modules.application.queries import is_on
from core.permissions.application.access import has_permission
from core.permissions.application.records import visible
from core.search.registry import SearchSource, search_sources

# why: one letter fits almost everything and makes the database read whole tables.
SHORTEST = 2
FROM_ONE_SOURCE = 5


@dataclass(frozen=True, slots=True)
class Hit:
    record: ObjectRef
    title: str


def search(user: StaffUser, text: str) -> list[Hit]:
    wanted = text.strip()
    if len(wanted) < SHORTEST:
        return []
    return [
        hit
        for source in search_sources
        if is_on(source.module, user) and has_permission(user, source.view)
        for hit in _hits(user, source, wanted)
    ]


def _hits(user: StaffUser, source: SearchSource, wanted: str) -> Iterator[Hit]:
    # why: Django refuses to narrow down a query that already has a limit, so a source that cuts
    # its answer before the rights are checked fails at once.
    for record in visible(user, source.find(wanted))[:FROM_ONE_SOURCE]:
        yield Hit(ObjectRef(source.kind, record.pk), source.title(record))
