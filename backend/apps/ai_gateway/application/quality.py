"""How well a model reads the made-up mails (docs/10 §5). With a real one Krystian runs it."""

import json
from collections.abc import Collection, Mapping
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

from apps.ai_gateway.application.errors import AiAnswerError
from apps.ai_gateway.application.gateway import ForeignText
from apps.ai_gateway.application.mail import read_mail
from apps.ai_gateway.application.ports import AiUnavailableError
from apps.ai_gateway.domain.mail_form import MailForm, read_mail_form
from core.actions.application.context import Context
from core.dataclass.classes import DataClass

_MAILS = Path(__file__).resolve().parent.parent / "examples" / "mails.json"
# Free text: two good answers may differ, so it only has to be there, and the form sees to that.
_NOT_COMPARED = {"need"}


@dataclass(frozen=True, slots=True, kw_only=True)
class Example:
    name: str
    text: str = field(repr=False)
    expected: Mapping[str, str] = field(repr=False)


@dataclass(frozen=True, slots=True)
class Miss:
    name: str
    # Fields that differ, or "answer" when there was none or it did not fit the form.
    fields: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Score:
    all: int
    misses: tuple[Miss, ...]

    @property
    def hits(self) -> int:
        return self.all - len(self.misses)


def examples() -> tuple[Example, ...]:
    return tuple(Example(**one) for one in json.loads(_MAILS.read_text(encoding="utf-8")))


def quality_of(ctx: Context, mails: Collection[Example]) -> Score:
    """Asks about every mail, so it costs as many calls as there are mails. Proposes nothing."""
    misses = (Miss(one.name, _wrong(ctx, one)) for one in mails)
    return Score(len(mails), tuple(miss for miss in misses if miss.fields))


def _wrong(ctx: Context, one: Example) -> tuple[str, ...]:
    # The examples are made up and public in our repository.
    mail = ForeignText(text=one.text, origin=f"mail:{one.name}", data_class=DataClass.PUBLIC)
    asking = replace(ctx, idempotency_key=f"{ctx.idempotency_key}:{one.name}")
    try:
        said = _compared(read_mail(asking, mail).content)
    except AiAnswerError, AiUnavailableError:
        return ("answer",)
    expected = _compared(read_mail_form(one.expected))
    return tuple(sorted(name for name in expected if said[name] != expected[name]))


def _compared(form: MailForm) -> dict[str, object]:
    return {name: value for name, value in asdict(form).items() if name not in _NOT_COMPARED}
