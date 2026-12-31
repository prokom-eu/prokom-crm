"""How much AI may cost in a month (docs/10 §3)."""

from datetime import datetime, time
from decimal import Decimal

from django.db.models import Sum

from apps.ai_gateway.application.errors import AiLimitReachedError
from apps.ai_gateway.models import AiCall
from core.calendar.business_calendar import COMPANY_ZONE, company_day
from core.locks import lock_name
from core.settings.application.queries import current
from core.settings.registry import SettingKey, whole_number

MONTHLY_LIMIT = SettingKey(
    key="ai_gateway.monthly_limit_usd",
    description="Ile dolarów może kosztować AI w miesiącu; zero zatrzymuje AI",
    start=100,
    read=whole_number(0, 10_000),
)


def require_within_limit(now: datetime, worst_cost: Decimal) -> None:
    """Holds until the end of the action: save the call in it, with the cost it may have."""
    # why: questions asked at once would all see the same sum and all fit in the limit.
    lock_name("ai_gateway:budget")
    limit, spent = current(MONTHLY_LIMIT), _spent_since(_start_of_month(now))
    if spent >= limit or spent + worst_cost > limit:
        raise AiLimitReachedError


def _spent_since(start: datetime) -> Decimal:
    calls = AiCall.objects.filter(started_at__gte=start)
    return calls.aggregate(total=Sum("cost_usd"))["total"] or Decimal(0)


def _start_of_month(now: datetime) -> datetime:
    return datetime.combine(company_day(now).replace(day=1), time(), COMPANY_ZONE)
