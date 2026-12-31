"""When we call the customer back (docs/06 §3)."""

from datetime import date, datetime, timedelta

from core.calendar.business_calendar import COMPANY_ZONE, BusinessCalendar, company_day


def business_days_after(calendar: BusinessCalendar, moment: datetime, days: int) -> datetime:
    """The end of work on that day: the call may be made at any time before."""
    return _closing(calendar, calendar.add_business_days(company_day(moment), days))


def days_after(calendar: BusinessCalendar, moment: datetime, days: int) -> datetime:
    """Ordinary days, but nobody calls on a free one, so then on the next business day."""
    day = company_day(moment) + timedelta(days=days)
    if not calendar.is_business_day(day):
        day = calendar.add_business_days(day, 1)
    return _closing(calendar, day)


def call_before_end(calendar: BusinessCalendar, moment: datetime, last_day: date) -> datetime:
    """The next business day, or already today when that one comes after the last day."""
    today = company_day(moment)
    next_one = calendar.add_business_days(today, 1)
    return _closing(calendar, next_one if next_one <= last_day else today)


def _closing(calendar: BusinessCalendar, day: date) -> datetime:
    return datetime.combine(day, calendar.hours.closes, COMPANY_ZONE)
