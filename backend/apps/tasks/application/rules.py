"""Numbers of days in reminders; the company changes them without a programmer (docs/06 §3)."""

from uuid import UUID

from apps.cases.application.work import case_for_rule, people_who_see
from apps.tasks.application.errors import NobodyToRemindError
from core.auth.application.people import owners
from core.settings.registry import SettingKey, whole_number

_LONGEST = 365
CALL_AFTER_OFFER = SettingKey(
    key="tasks.call_after_offer_days",
    description="Po ilu dniach roboczych od wysłania oferty dzwonimy",
    start=2,
    read=whole_number(0, _LONGEST),
)
CALL_AFTER_PURCHASE = SettingKey(
    key="tasks.call_after_purchase_days",
    description="Po ilu dniach od wygranej sprawy pytamy, czy wszystko działa",
    start=14,
    read=whole_number(0, _LONGEST),
)
SETTINGS = (CALL_AFTER_OFFER, CALL_AFTER_PURCHASE)


def who_acts_for(case_id: UUID) -> UUID:
    """The owner of the case. When they have left, an owner of the system, so nothing is lost."""
    leader = case_for_rule(case_id).owner_id
    if leader and people_who_see(case_id, [leader]):
        return leader
    # why ordered: always the same person, whatever order the database gives.
    owner = owners().filter(is_active=True).order_by("pk").first()
    if owner is None:
        raise NobodyToRemindError
    return owner.pk
