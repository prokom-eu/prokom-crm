"""`@command`: the right, the transaction, the key and the event of every change (ADR 0002)."""

from collections.abc import Callable
from dataclasses import replace
from typing import Concatenate, cast, get_type_hints
from uuid import UUID

from django.db import transaction

from core.actions.application.context import Context, HumanOnlyError, OutsideActionError, Run
from core.actions.application.idempotency import claim, finish
from core.actions.registry import ActionInfo, ActionRegistry, registry
from core.auth.application.locking import AccountChangedError
from core.auth.models import StaffUser
from core.events.application.log import all_recorded
from core.events.domain.actor import ActorKind


class MissingEventError(RuntimeError):
    """The action changed something without the trace it had promised."""


class UnprotectedActionError(RuntimeError):
    """An idempotent action was called by one that is not: a repeated call would act again."""


class InvalidResultError(TypeError):
    """An action with a key returns more than an identifier.

    A repeated call gives back what was stored, and a stored record would show data that the
    person may have lost the right to see.
    """


_RESULTS = (UUID, UUID | None, type(None))


class Command[**P, R]:
    def __init__(self, info: ActionInfo, function: Callable[Concatenate[Context, P], R]) -> None:
        if info.idempotent and get_type_hints(function).get("return") not in _RESULTS:
            raise InvalidResultError(info.name)
        self.info = info
        self._function = function

    def __call__(self, ctx: Context, *args: P.args, **inputs: P.kwargs) -> R:
        if args:
            raise TypeError(f"{self.info.name}: named arguments only")  # noqa: TRY003 why: one use
        if ctx.run is not None and ctx.run.finished:
            # why: a context kept for later, e.g. in `on_commit`, is no longer covered by any key.
            raise OutsideActionError(self.info.name)
        if self.info.human_only and ctx.actor.kind is not ActorKind.HUMAN:
            raise HumanOnlyError(permission=self.info.permission)
        with transaction.atomic():
            if self.info.idempotent and ctx.run is None:
                return self._execute_once(ctx, *args, **inputs)
            return self._execute(self._enter(ctx), *args, **inputs)

    def _execute_once(self, ctx: Context, *args: P.args, **inputs: P.kwargs) -> R:
        record, is_first = claim(ctx, self.info.name, inputs)
        # why: after the claim, because it may wait, and the right may be gone by then.
        running = self._enter(ctx)
        if not is_first:
            return cast("R", record.result_id)
        result = self._execute(running, *args, **inputs)
        finish(record, cast("UUID | None", result))
        return result

    def _enter(self, ctx: Context) -> Context:
        guarded = ctx.run is not None and ctx.run.protected
        run = Run(emits=self.info.emits, protected=self.info.idempotent or guarded)
        running = replace(ctx, user=_as_now(ctx.user) if ctx.user else None, run=run)
        running.require_right(self.info.permission)
        if ctx.run is not None and self.info.idempotent and not guarded:
            raise UnprotectedActionError(self.info.name)
        return running

    def _execute(self, ctx: Context, *args: P.args, **inputs: P.kwargs) -> R:
        assert ctx.run is not None  # noqa: S101 why: `_enter` has just set it
        try:
            result = self._function(ctx, *args, **inputs)
        finally:
            ctx.run.finished = True
        # why: asks the database, because a savepoint could have taken an event back.
        if not ctx.run.events or not all_recorded(ctx.run.events):
            raise MissingEventError(self.info.name, self.info.emits)
        return result


def _as_now(seen: StaffUser) -> StaffUser:
    """The person as the database knows them: the role or the account may have just changed."""
    current = StaffUser.objects.get(pk=seen.pk)
    if current.session_version != seen.session_version:
        # why: a new password ended the sessions, and this request may belong to a thief.
        raise AccountChangedError
    return current


def command[**P, R](  # noqa: PLR0913 why: a declaration, every part of it named
    *,
    name: str,
    description: str,
    permission: str,
    emits: str,
    idempotent: bool,
    human_only: bool,
    catalogue: ActionRegistry = registry,
) -> Callable[[Callable[Concatenate[Context, P], R]], Command[P, R]]:
    info = ActionInfo(
        name=name,
        description=description,
        permission=permission,
        emits=emits,
        idempotent=idempotent,
        human_only=human_only,
    )

    def declare(function: Callable[Concatenate[Context, P], R]) -> Command[P, R]:
        action = Command(info, function)
        catalogue.register(action)
        return action

    return declare
