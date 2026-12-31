"""When a draft comes back to whoever has to finish it (docs/06 §4)."""

from datetime import datetime, time, timedelta

from core.calendar.business_calendar import COMPANY_ZONE, BusinessCalendar, company_day

USUAL_HOUR = time(16)
_WHEN_A_CUSTOMER_WAITS = timedelta(hours=1)


def when_to_remind(
    calendar: BusinessCalendar, now: datetime, hour: time, *, waits_today: bool
) -> datetime:
    """The same day at the hour of the person; after that hour, on the next business day.

    A customer who waits today cannot wait for the next day, nor always for that hour.
    """
    day = company_day(now)
    today = datetime.combine(day, hour, COMPANY_ZONE)
    if waits_today:
        soon = now + _WHEN_A_CUSTOMER_WAITS
        return min(soon, today) if today > now else soon
    if today > now:
        return today
    return datetime.combine(calendar.add_business_days(day, 1), hour, COMPANY_ZONE)
