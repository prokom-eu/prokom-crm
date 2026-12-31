"""Finds a name although somebody mistyped it or left Polish letters out."""

from typing import Any

from django.contrib.postgres.search import TrigramWordSimilarity
from django.db.models import Func, Model, Q, QuerySet, TextField, Value
from django.db.models.expressions import Combinable
from django.db.models.functions import Lower

from core.domain.text import plain_text

# How much of a word has to agree: "watar" finds "Watra", and "rolnik" does not find "Rolety".
_CLOSE_ENOUGH = 0.5
_SHORTEST_MISTYPED = 4
# why: every word is one more comparison with each record.
_MOST_WORDS = 8


def plain(field: str | Combinable) -> Func:
    """In the database the same letters as `plain_text` gives; signs stay, words do not care."""
    return Func(Lower(field), function="unaccent", output_field=TextField())


def fitting[M: Model](records: QuerySet[M], name: str | Combinable, text: str) -> QuerySet[Any]:
    """Those whose name has every word of the text, the best first. Adds `fit`, from 0 to 1."""
    words = plain_text(text).split()[:_MOST_WORDS]
    if not words:
        # why: whoever asks sorts by `fit`, also when there is nothing to sort.
        return records.annotate(fit=Value(0.0)).none()
    found: QuerySet[Any] = records.alias(searched=plain(name)).annotate(
        fit=TrigramWordSimilarity(" ".join(words), "searched")
    )
    for at, word in enumerate(words):
        has_word = Q(searched__contains=word)
        if _may_be_mistyped(word):
            found = found.alias(**{f"like_{at}": TrigramWordSimilarity(word, "searched")})
            has_word |= Q(**{f"like_{at}__gte": _CLOSE_ENOUGH})
        found = found.filter(has_word)
    return found.order_by("-fit")


def _may_be_mistyped(word: str) -> bool:
    # why: in a short word one letter is too much, and another number is another case or a phone.
    return len(word) >= _SHORTEST_MISTYPED and word.isalpha()
