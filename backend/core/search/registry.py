"""What the one field of search looks through. Each app registers its own records."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

from django.db.models import Model, QuerySet


class DuplicateSourceError(ValueError):
    pass


def _nothing_more(_record: Any) -> str:
    return ""


@dataclass(frozen=True, slots=True, kw_only=True)
class SearchSource:
    """The app says how to find its records and what to call them.

    Rights are not its business: the core narrows the answer down afterwards, so `find` returns a
    query from the best to the worst, without a limit. `find`, `title` and `detail` use only fields
    that everybody with the `view` permission may see: a hit on a hidden one gives it away.
    """

    # The one from `ObjectRef`; the screen knows from it where to go.
    kind: str
    model: type[Model]
    # Code of the module and the permission to look at its records.
    module: str
    view: str
    find: Callable[[str], QuerySet[Any]]
    title: Callable[[Any], str]
    # One more word to tell two similar ones apart. The same limits as for `title`.
    detail: Callable[[Any], str] = _nothing_more


class SearchSources:
    def __init__(self) -> None:
        self._sources: dict[str, SearchSource] = {}

    def register(self, source: SearchSource) -> None:
        # why: Django may start an app twice (tests with other settings); the same entry is fine.
        if self._sources.get(source.kind, source) != source:
            raise DuplicateSourceError(source.kind)
        self._sources[source.kind] = source

    def __iter__(self) -> Iterator[SearchSource]:
        return iter(self._sources.values())


search_sources = SearchSources()
