"""`@command`: the right, the transaction, the key and the event of every change (ADR 0002)."""

from collections.abc import Callable
from dataclasses import replace
from typing import Concatenate, get_type_hints

from django.db import transaction

from core.actions.application.context import Context, HumanOnlyError, Run
from core.actions.application.idempotency import claim
from core.actions.domain.codec import dump, loader
from core.actions.registry import ActionInfo, ActionRegistry, registry
from core.auth.models import StaffUser
from core.events.application.log import any_recorded
from core.events.domain.actor import ActorKind


class MissingEventError(RuntimeError):
    """The action changed something without the trace it had promised."""


class UnprotectedActionError(RuntimeError):
    """An idempotent action was called by one that is not: a repeated call would act again."""


class Command[**P, R]:
    def __init__(self, info: ActionInfo, function: Callable[Concatenate[Context, P], R]) -> None:
        self.info = info
        self._function = function
        self._load = loader(get_type_hints(function)["return"]) if info.idempotent else None

    def __call__(self, ctx: Context, *args: P.args, **inputs: P.kwargs) -> R:
        if args:
            raise TypeError(f"{self.info.name}: named arguments only")  # noqa: TRY003 why: one use
        if self.info.human_only and ctx.actor.kind is not ActorKind.HUMAN:
            raise HumanOnlyError(permission=self.info.permission)
        with transaction.atomic():
            running = self._enter(ctx)
            if self._load is None or ctx.run is not None:
                return self._execute(running, *args, **inputs)
            stored, is_first = claim(ctx, self.info.name, inputs)
            if not is_first:
                result: R = self._load(stored.result)
                return result
            result = self._execute(running, *args, **inputs)
            stored.result = dump(result)
            stored.save(update_fields=["result"])
            return result

    def _enter(self, ctx: Context) -> Context:
        guarded = ctx.run is not None and ctx.run.protected
        # why: the account may have been disabled since the request began.
        user = StaffUser.objects.get(pk=ctx.user.pk) if ctx.user else None
        run = Run(emits=self.info.emits, protected=self.info.idempotent or guarded)
        running = replace(ctx, user=user, run=run)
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
        # why: asks the database, because a savepoint could have taken the event back.
        if not any_recorded(ctx.run.events):
            raise MissingEventError(self.info.name, self.info.emits)
        return result


def command[**P, R](  # noqa: PLR0913 why: a declaration, every part of it named
    *,
    name: str,
    description: str,
    permission: str,
    emits: str,
    idempotent: bool = False,
    human_only: bool = False,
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
