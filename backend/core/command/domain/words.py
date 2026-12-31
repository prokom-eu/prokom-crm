"""Polish names in any grammatical case. A simple rule, so the same words always mean the same."""

import re
from dataclasses import dataclass
from functools import lru_cache

from core.domain.text import plain_text

# The longest first. After `plain_text`, so without Polish letters.
_ENDINGS = re.compile(
    r"(iego|iemu|ach|ami|owi|ego|emu|iej|iem|ich|ymi|imi|iu|om|em|ie|ej|ia|ii|ym|im|ow|[aeiouy])$"
)
_SHORTEST_STEM = 2
_BEGINNING = 3
_VOWELS = "aeiouy"
# "Paweł" and "Pawła": the last vowel of a stem disappears.
_FLEETING = re.compile(rf"e(?=[^{_VOWELS}]$)")
# "Zajazd" and "w Zajeździe", "Dąb" and "Dębu": the last vowel of a stem changes.
_CHANGING = re.compile(rf"[ae](?=[^{_VOWELS}]+$)")
# Say what kind of place it is, not which one.
_COMMON = frozenset(
    [
        "apartamenty",
        "apteka",
        "bar",
        "biuro",
        "cukiernia",
        "dom",
        "firma",
        "gmina",
        "gospoda",
        "gospodarstwo",
        "hotel",
        "karczma",
        "kawiarnia",
        "osrodek",
        "parafia",
        "pensjonat",
        "pizzeria",
        "przedsiebiorstwo",
        "przedszkole",
        "restauracja",
        "schronisko",
        "sklep",
        "szkola",
        "uslugi",
        "urzad",
        "willa",
        "zajazd",
        "zaklad",
    ]
)
_SHORTEST_WORD = 3


def words_of(text: str) -> tuple[str, ...]:
    """Those that may be a part of a name."""
    return tuple(word for word in plain_text(text).split() if len(word) >= _SHORTEST_WORD)


@lru_cache(maxsize=10_000)
def stem(word: str) -> str:
    short = _ENDINGS.sub("", word)
    kept = short if len(short) >= _SHORTEST_STEM else word
    # "Orzeł" and "do Orła".
    kept = kept.replace("rz", "r")
    # "W Zajeździe" ends like "Zajazd" again.
    return re.sub(r"dz$", "d", kept)


def _forms(word: str) -> set[str]:
    """ "W aptece" comes from "Apteka" and "o Marcie" from "Marta": both end the same."""
    kept = stem(word)
    return {kept, f"{kept[:-1]}k", f"{kept[:-1]}t"} if kept.endswith("c") else {kept}


@lru_cache(maxsize=10_000)
def likeness(one: str, other: str) -> int:
    """How sure we are that it is one word: 2 for the same stem, 1 for a changed vowel, or 0.

    Only the last vowel may differ, or "Karola" would be "Król" and "Heleny" would be "Halny".
    """
    if _forms(one) & _forms(other):
        return 2
    first, second = stem(one), stem(other)
    is_lost = _FLEETING.sub("", first) == second or first == _FLEETING.sub("", second)
    is_changed = first[0] == second[0] and _CHANGING.sub("*", first) == _CHANGING.sub("*", second)
    return int(is_lost or is_changed)


def beginning(word: str) -> str:
    """How every word that is like this one begins, as a regular expression of plain letters."""
    letters = stem(word)[:_BEGINNING]
    begins = ""
    for at, letter in enumerate(letters):
        is_after_consonant = at > 0 and letters[at - 1] not in _VOWELS
        if letter in "ae":
            begins += "[ae]"
        elif letter == "c" and len(stem(word)) == at + 1:
            begins += "[ckt]"
        else:
            begins += f"{'e?' if is_after_consonant and letter not in _VOWELS else ''}{letter}"
        begins += "z?" if letter == "r" else ""
    return begins


@lru_cache(maxsize=1_000)
def is_common(word: str) -> bool:
    return any(likeness(word, common) for common in _COMMON)


@dataclass(frozen=True, slots=True)
class Fit:
    points: int = 0
    words: frozenset[str] = frozenset()


def fit(words: tuple[str, ...], *names: str) -> Fit:
    """How well they point at these names; not at all when they only say what kind it is."""
    of_names = [one for name in names for one in words_of(name)]
    points = {word: max((likeness(word, one) for one in of_names), default=0) for word in words}
    fitting = frozenset(word for word, count in points.items() if count)
    if all(is_common(word) for word in fitting):
        return Fit()
    return Fit(sum(points.values()), fitting)
