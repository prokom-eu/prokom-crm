"""Who stands behind an event (docs/05 §3)."""

import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Self
from uuid import UUID

from core.domain.errors import DomainError

_AUTOMATION = re.compile(r"[a-z][a-z_]*(\.[a-z][a-z_]*)+")


class ActorKind(StrEnum):
    HUMAN = "human"
    AUTOMATION = "automation"
    AGENT = "agent"
    CUSTOMER = "customer"
    # Somebody who has not proved who they are, e.g. a wrong password, also in an open session.
    ANONYMOUS = "anonymous"


WITHOUT_ACCOUNT = frozenset({ActorKind.AUTOMATION, ActorKind.ANONYMOUS})


class InvalidActorError(DomainError, code="invalid_actor"):
    """The data does not say who acted."""


@dataclass(frozen=True, slots=True)
class Actor:
    kind: ActorKind
    id: UUID | None = None
    # Code of the automation, e.g. "reports.nightly"; it has no account, so it has no `id`.
    automation: str = ""
    # The person an agent works for.
    on_behalf_of: UUID | None = None

    def __post_init__(self) -> None:
        named = self.kind is ActorKind.AUTOMATION
        name_fits = bool(_AUTOMATION.fullmatch(self.automation)) if named else not self.automation
        has_account = self.id is not None
        works_for_somebody = self.on_behalf_of is not None
        if (
            not name_fits
            or has_account == (self.kind in WITHOUT_ACCOUNT)
            or works_for_somebody != (self.kind is ActorKind.AGENT)
        ):
            raise InvalidActorError(kind=self.kind)

    @classmethod
    def person(cls, staff_id: UUID) -> Self:
        return cls(ActorKind.HUMAN, staff_id)

    @classmethod
    def agent(cls, agent_id: UUID, *, on_behalf_of: UUID) -> Self:
        return cls(ActorKind.AGENT, agent_id, on_behalf_of=on_behalf_of)

    @classmethod
    def automated(cls, code: str) -> Self:
        return cls(ActorKind.AUTOMATION, automation=code)
