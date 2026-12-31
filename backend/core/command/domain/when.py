"""A day and an hour in a sentence: "jutro o 9", "w piątek", "4 stycznia o 11:30"."""

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

_FOLDED = str.maketrans("ąćęłńóśźż", "acelnoszz")
_WEEKDAYS = (
    ("poniedzialek", "poniedzialku"),
    ("wtorek", "wtorku"),
    ("srode", "srody"),
    ("czwartek", "czwartku"),
    ("piatek", "piatku"),
    ("sobote", "soboty"),
    ("niedziele", "niedzieli"),
)
_MONTHS = [
    "stycznia",
    "lutego",
    "marca",
    "kwietnia",
    "maja",
    "czerwca",
    "lipca",
    "sierpnia",
    "wrzesnia",
    "pazdziernika",
    "listopada",
    "grudnia",
]
_CLOSE = {"dzis": 0, "dzisiaj": 0, "jutro": 1, "pojutrze": 2, "za tydzien": 7}

_HOUR = re.compile(r"\bo\s+(\d{1,2})(?:[:.](\d{2}))?\b|\b(\d{1,2}):(\d{2})\b")
_CLOSE_DAY = re.compile(r"\b(?:na\s+|do\s+)?(dzis(?:iaj)?|jutro|pojutrze|za\s+tydzien)\b")
_IN_DAYS = re.compile(r"\bza\s+(\d{1,3})\s+dni\b")
_WEEKDAY = re.compile(
    rf"\b(?:we?|na|do)\s+({'|'.join(name for names in _WEEKDAYS for name in names)})\b"
)
_NAMED_DATE = re.compile(
    rf"\b(?:na\s+|do\s+)?(\d{{1,2}})\s+({'|'.join(_MONTHS)})(?:\s+(\d{{4}}))?\b"
)
_SHORT_DATE = re.compile(r"\b(?:na\s+|do\s+)?(\d{1,2})\.(\d{2})(?:\.(\d{4}))?\b(?!\s*(?:zl|%))")


@dataclass(frozen=True, slots=True)
class When:
    day: date | None = None
    hour: time | None = None


def fold(text: str) -> str:
    """Without Polish letters, but every sign on its place, so a part can be cut out."""
    return "".join(
        small if len(small := sign.lower().translate(_FOLDED)) == 1 else sign for sign in text
    )


def read_when(text: str, now: datetime) -> tuple[When, str]:
    """The moment and the text without it. `now` is on the clock of the company."""
    day, rest = _day(text, now.date())
    hour, rest = _hour(rest)
    return When(day, hour), rest


def moment(when: When, now: datetime, usual_hour: time) -> datetime | None:
    """An hour alone is the nearest one, a day alone gets the usual hour."""
    if when.day is None and when.hour is None:
        return None
    day = when.day or now.date()
    at = datetime.combine(day, when.hour or usual_hour, now.tzinfo)
    if when.day is None and at <= now:
        at = datetime.combine(day + timedelta(days=1), at.time(), now.tzinfo)
    return at


def _day(text: str, today: date) -> tuple[date | None, str]:
    folded = fold(text)
    if found := _CLOSE_DAY.search(folded):
        days = _CLOSE[" ".join(found[1].split())]
        return today + timedelta(days=days), _without(text, found)
    if found := _IN_DAYS.search(folded):
        return today + timedelta(days=int(found[1])), _without(text, found)
    if found := _WEEKDAY.search(folded):
        wanted = next(at for at, names in enumerate(_WEEKDAYS) if found[1] in names)
        # "W środę" said on Wednesday is the next one.
        ahead = (wanted - today.weekday()) % 7 or 7
        return today + timedelta(days=ahead), _without(text, found)
    if found := _NAMED_DATE.search(folded):
        return _dated(text, found, _MONTHS.index(found[2]) + 1, today)
    if found := _SHORT_DATE.search(folded):
        return _dated(text, found, int(found[2]), today)
    return None, text


def _dated(text: str, found: re.Match[str], month: int, today: date) -> tuple[date | None, str]:
    years = (int(found[3]),) if found[3] else (today.year, today.year + 1)
    for year in years:
        try:
            day = date(year, month, int(found[1]))
        except ValueError:
            continue
        if found[3] or day >= today:
            return day, _without(text, found)
    return None, text


def _hour(text: str) -> tuple[time | None, str]:
    found = _HOUR.search(fold(text))
    if not found:
        return None, text
    hour, minute = int(found[1] or found[3]), int(found[2] or found[4] or 0)
    try:
        return time(hour, minute), _without(text, found)
    except ValueError:
        return None, text


def _without(text: str, found: re.Match[str]) -> str:
    return f"{text[: found.start()]} {text[found.end() :]}"
