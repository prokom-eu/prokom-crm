"""Who acts, with whose rights, when and under which number (docs/05 §4)."""

from collections.abc import Set
from dataclasses import dataclass, field
from typing import Self
from uuid import UUID

from django.db.models import Model

from core.auth.models import StaffUser
from core.domain.clock import Clock
from core.domain.ids import ObjectRef, new_id
from core.events.application.log import Fields, record_event
from core.events.domain.actor import Actor, ActorKind, InvalidActorError
from core.events.domain.recorded import RecordedEvent
from core.permissions.application.access import AccessDeniedError, require_permission
from core.permissions.application.records import RecordDeniedError, record_rules, require_object
from core.permissions.registry import registry


class HumanOnlyError(AccessDeniedError, code="human_only"):
    """An agent or an automation tried an action reserved for people."""


class OutsideActionError(RuntimeError):
    """Something tried to record an event without an action, or after the action had ended."""


class UndeclaredEventError(RuntimeError):
    """The action recorded an event that its declaration does not mention."""


@dataclass(slots=True)
class Run:
    """One execution of one action."""

    emits: str
    # True when a key would stop a repeated call: of this action or of the one that calls it.
    protected: bool
    events: list[UUID] = field(default_factory=list)
    finished: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class Context:
    actor: Actor
    clock: Clock
    # The person whose rights decide; None for an automation.
    user: StaffUser | None = None
    # Rights of an automation, listed in the code that starts it.
    granted: Set[str] = frozenset()
    correlation_id: UUID = field(default_factory=new_id)
    idempotency_key: str = ""
    # Filled in by `@command`.
    run: Run | None = None

    def __post_init__(self) -> None:
        person = self.user.pk if self.user else None
        expected = {
            ActorKind.HUMAN: self.actor.id,
            ActorKind.AGENT: self.actor.on_behalf_of,
            ActorKind.AUTOMATION: None,
        }
        # why: a missing person would leave nobody whose rights could be checked.
        if self.actor.kind not in expected or person != expected[self.actor.kind]:
            raise InvalidActorError(kind=self.actor.kind)
        if self.granted and self.user:
            raise InvalidActorError(kind=self.actor.kind)

    @classmethod
    def for_person(cls, user: StaffUser, *, clock: Clock, idempotency_key: str = "") -> Self:
        return cls(
            actor=Actor.person(user.pk), user=user, clock=clock, idempotency_key=idempotency_key
        )

    @classmethod
    def for_reaction(cls, event: RecordedEvent, *, granted: Set[str], clock: Clock) -> Self:
        """A reaction to an event. Delivered again, it uses the same key, so it acts once.

        One key means one call of a given action by one subscriber for one event.
        """
        return cls(
            actor=Actor.automated(event.delivered_to),
            granted=granted,
            clock=clock,
            correlation_id=event.correlation_id,
            idempotency_key=f"event:{event.id}",
        )

    @classmethod
    def for_service(
        cls, name: str, *, granted: Set[str], clock: Clock, idempotency_key: str = ""
    ) -> Self:
        """A program that has shown its token. The app that lets it in names it and its rights."""
        return cls(
            actor=Actor.automated(name),
            granted=granted,
            clock=clock,
            idempotency_key=idempotency_key,
        )

    @classmethod
    def for_schedule(cls, name: str, *, granted: Set[str], clock: Clock) -> Self:
        """The schedule of the server: nobody asked, only the time has come.

        Without a key, so it calls only actions that find out by themselves what is left to do.
        """
        return cls(actor=Actor.automated(name), granted=granted, clock=clock)

    def require_right(self, permission: str) -> None:
        if self.user:
            require_permission(self.user, permission)
        # why: `get` refuses a mistyped code, also when the same typo is in `granted`.
        elif registry.get(permission).code not in self.granted:
            raise AccessDeniedError(permission=permission)

    def require_person(self) -> StaffUser:
        """For an action that keeps the name of the person who did it."""
        if self.user is None:
            raise InvalidActorError(kind=self.actor.kind)
        return self.user

    def require_object(self, record: Model) -> None:
        """Call it before changing the record.

        An automation has no records of its own, so it only has to name one that exists and that
        has a rule. What it may touch is limited by its actions.
        """
        if self.user:
            require_object(self.user, record)
            return
        record_rules.get(type(record))
        if not type(record)._default_manager.filter(pk=record.pk).exists():
            raise RecordDeniedError

    def record(  # noqa: PLR0913 why: as in `record_event`
        self,
        name: str,
        *,
        subject: ObjectRef,
        customer_id: UUID | None = None,
        case_id: UUID | None = None,
        before: Fields | None = None,
        after: Fields | None = None,
        data: Fields | None = None,
    ) -> None:
        if self.run is None or self.run.finished:
            raise OutsideActionError(name)
        if name != self.run.emits:
            raise UndeclaredEventError(name)
        event = record_event(
            name,
            actor=self.actor,
            correlation_id=self.correlation_id,
            occurred_at=self.clock.now(),
            subject=subject,
            customer_id=customer_id,
            case_id=case_id,
            before=before,
            after=after,
            data=data,
        )
        self.run.events.append(event.pk)
