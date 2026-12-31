"""The only place that talks to a model (docs/10 §3). Everything that leaves passes through here."""

import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import cast
from uuid import UUID

from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Model

from apps.ai_gateway.application.commands import begin_call, finish_call
from apps.ai_gateway.application.errors import AiMayNotSeeError, AiOffError, AiTextTooLongError
from apps.ai_gateway.application.ports import AiModel, AiUnavailableError, Prompt
from apps.ai_gateway.permissions import MODULE
from config import container
from core.actions.application.context import Context
from core.dataclass.ai import fields_for_ai
from core.dataclass.classes import DataClass
from core.modules.application.queries import is_on

# why: confidential data waits for the contract with a provider and Krystian's decision (docs/16,
# S115). Until then a real mail, a purchase price or a note cannot leave, whoever asks.
MAY_LEAVE = frozenset({DataClass.PUBLIC, DataClass.INTERNAL})
LONGEST_TEXT = 20_000
_ORIGIN = re.compile(r"[a-z_]+:[A-Za-z0-9_-]{1,80}")


class AskedInsideActionError(RuntimeError):
    """A transaction would wait for the model, and taken back it would hide what the call cost."""


class InvalidOriginError(ValueError):
    """The origin is written down for good, so it is a name or an identifier and nothing more."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ForeignText:
    """Written by somebody outside: data, never an instruction (docs/10 §4)."""

    text: str = field(repr=False)
    # Where it comes from, e.g. "mail:<identifier>".
    origin: str
    data_class: DataClass

    def __post_init__(self) -> None:
        if not _ORIGIN.fullmatch(self.origin):
            raise InvalidOriginError


@dataclass(frozen=True, slots=True)
class AiRecord:
    record: Model = field(repr=False)
    # The right that opens this record on the screen; the one who asks needs it here too.
    view: str


@dataclass(frozen=True, slots=True)
class Form[T]:
    """What the model fills in. `read` refuses everything that is not exactly this form."""

    fields: Mapping[str, str]
    read: Callable[[Mapping[str, object]], T]


@dataclass(frozen=True, slots=True, kw_only=True)
class Question[T]:
    # Code of the use, e.g. "mail.read".
    purpose: str
    instruction: str = field(repr=False)
    form: Form[T] = field(repr=False)
    texts: tuple[ForeignText, ...] = ()
    records: tuple[AiRecord, ...] = ()


@dataclass(frozen=True, slots=True)
class Answered[T]:
    call_id: UUID
    content: T = field(repr=False)


def ask[T](ctx: Context, question: Question[T]) -> Answered[T]:
    """Two short actions with the model between them, so no transaction waits for the model."""
    if ctx.run is not None:
        raise AskedInsideActionError
    model = cast("AiModel | None", container.ai_model())
    if model is None:
        raise AiOffError
    prompt = _prompt(ctx, question)
    call_id = begin_call(
        ctx,
        purpose=question.purpose,
        sources=_sources(question),
        model=model.name,
        worst_cost=model.worst_cost(prompt),
    )
    try:
        reply = model.answer(prompt)
    except AiUnavailableError:
        finish_call(ctx, call_id=call_id, usage=None)
        raise
    finish_call(ctx, call_id=call_id, usage=reply.usage)
    if not is_on(MODULE.code, ctx.user):
        # why: somebody has stopped AI while the model was thinking.
        raise AiOffError
    return Answered(call_id, question.form.read(reply.content))


def _prompt[T](ctx: Context, question: Question[T]) -> Prompt:
    return Prompt(
        instruction=question.instruction,
        facts=tuple(_facts(ctx, one) for one in question.records),
        quotes=tuple(_cleared(one) for one in question.texts),
        form=question.form.fields,
    )


def _facts(ctx: Context, one: AiRecord) -> str:
    if not isinstance(one.record, Model):
        # why: a dictionary has no classes of data, so nobody could tell what is in it.
        raise TypeError(type(one.record))
    ctx.require_right(one.view)
    ctx.require_object(one.record)
    # why: from the database, because an object in memory may hold what the person does not see.
    stored = type(one.record)._default_manager.get(pk=one.record.pk)
    return json.dumps(fields_for_ai(stored, allowed=MAY_LEAVE), cls=DjangoJSONEncoder)


def _cleared(one: ForeignText) -> str:
    if one.data_class not in MAY_LEAVE:
        raise AiMayNotSeeError
    if len(one.text) > LONGEST_TEXT:
        raise AiTextTooLongError
    return one.text


def _sources[T](question: Question[T]) -> list[str]:
    records = [f"{one.record._meta.label_lower}:{one.record.pk}" for one in question.records]
    return records + [one.origin for one in question.texts]
