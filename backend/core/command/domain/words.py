"""Polish names in any grammatical case. A simple rule, so the same words always mean the same."""

import re

from core.domain.text import plain_text

# The longest first. After `plain_text`, so without Polish letters.
_ENDINGS = re.compile(
    r"(iego|iemu|ach|ami|owi|ego|emu|iej|iem|ich|ymi|imi|iu|om|em|ie|ej|ia|ii|ym|im|ow|[aeiouy])$"
)
_SHORTEST_STEM = 2
# "Zajazd" and "w Zajeździe", "Paweł" and "Pawła": these vowels change or disappear.
_CHANGING_VOWELS = re.compile(r"[aeo]")
_SHORTEST_SKELETON = 3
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


def stem(word: str) -> str:
    short = _ENDINGS.sub("", word)
    kept = short if len(short) >= _SHORTEST_STEM else word
    # "Jadwiga" keeps her own letters, but "w Zajeździe" ends like "Zajazd" again.
    return re.sub(r"c$", "k", re.sub(r"dz$", "d", re.sub(r"sc$", "st", kept)))


def is_same(one: str, other: str) -> bool:
    first, second = stem(one), stem(other)
    if first == second:
        return True
    skeleton = _CHANGING_VOWELS.sub("", first)
    return len(skeleton) >= _SHORTEST_SKELETON and skeleton == _CHANGING_VOWELS.sub("", second)


def is_common(word: str) -> bool:
    return any(is_same(word, common) for common in _COMMON)


def shared(words: tuple[str, ...], name: str) -> tuple[str, ...]:
    """The words that point at this name; none when they only say what kind of place it is."""
    of_name = words_of(name)
    fitting = tuple(word for word in words if any(is_same(word, one) for one in of_name))
    return fitting if any(not is_common(word) for word in fitting) else ()
