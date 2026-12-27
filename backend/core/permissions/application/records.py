"""May this person see this record? One rule serves the record and the list (docs/05 §2)."""

from collections.abc import Callable
from typing import Any
from uuid import UUID

from django.db.models import Model, QuerySet

from core.auth.models import StaffUser
from core.domain.errors import DomainError
from core.permissions.roles import Role

type RecordRule[M: Model] = Callable[[StaffUser, QuerySet[M]], QuerySet[M]]


class RecordDeniedError(DomainError, code="record_denied"):
    """The same for a foreign record and for one that does not exist."""


class MissingRecordRuleError(LookupError):
    """An app forgot to say who may see these records, so nobody may."""


class DuplicateRecordRuleError(ValueError):
    pass


class RecordRules:
    def __init__(self) -> None:
        self._rules: dict[type[Model], RecordRule[Any]] = {}

    def register[M: Model](self, model: type[M], rule: RecordRule[M]) -> None:
        # why: Django may start an app twice (tests with other settings); the same rule is fine.
        if self._rules.get(model, rule) is not rule:
            raise DuplicateRecordRuleError(model)
        self._rules[model] = rule

    def get[M: Model](self, model: type[M]) -> RecordRule[M]:
        try:
            return self._rules[model]
        except KeyError as error:
            raise MissingRecordRuleError(model) from error


record_rules = RecordRules()


def visible[M: Model](user: StaffUser, records: QuerySet[M]) -> QuerySet[M]:
    rule = record_rules.get(records.model)
    if not user.is_active:
        return records.none()
    return records if user.role == Role.OWNER else rule(user, records)


def get_visible[M: Model](user: StaffUser, records: QuerySet[M], pk: UUID) -> M:
    record = visible(user, records).filter(pk=pk).first()
    if record is None:
        raise RecordDeniedError
    return record


def require_object(user: StaffUser, record: Model) -> None:
    """Decides by what the database holds, so call it before changing the record, not after."""
    get_visible(user, type(record)._default_manager.all(), record.pk)
