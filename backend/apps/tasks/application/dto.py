from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from core.domain.ids import ObjectRef


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskData:
    title: str = field(repr=False)
    assignee_id: UUID
    due_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class PromiseData:
    text: str = field(repr=False)
    promised_by: UUID
    due_at: datetime
    contact_id: UUID | None = None


# What a task may be about. Offers and drafts join with their apps.
CASE, CUSTOMER = "case", "customer"


def about_case(case_id: UUID) -> ObjectRef:
    return ObjectRef(CASE, case_id)
