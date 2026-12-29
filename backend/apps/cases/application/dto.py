from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from apps.cases.domain.progress import CaseSource
from core.domain.money import Money


@dataclass(frozen=True, slots=True, kw_only=True)
class CaseData:
    """What people write about a case. The owner, the stage and the next step change separately."""

    title: str = field(repr=False)
    description: str = field(default="", repr=False)
    customer_id: UUID | None = None
    estimated: Money | None = field(default=None, repr=False)
    source: CaseSource = CaseSource.UNKNOWN


@dataclass(frozen=True, slots=True)
class NextStep:
    """What we do next and until when."""

    text: str = field(repr=False)
    at: datetime
