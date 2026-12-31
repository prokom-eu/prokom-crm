"""A sentence of this person: only commands, customers and colleagues that they may use."""

from calendar import Day
from datetime import date

from core.auth.models import StaffUser
from core.calendar.business_calendar import COMPANY_ZONE
from core.calendar.holidays import UnknownHolidaysError, polish_holidays
from core.command.domain.sentence import Named, Proposal, Verb, Warned, World, understand
from core.command.domain.words import beginning
from core.command.registry import BarCommand, bar_commands
from core.domain.clock import Clock
from core.modules.application.queries import modules_on
from core.permissions.application.access import has_permission
from core.permissions.application.records import visible
from core.permissions.application.team import people_who
from core.settings.application.company import WORKING_HOURS
from core.settings.application.queries import value_at

# why: comparing them all would take a second. Those with the most words of the sentence are first.
_MOST_CUSTOMERS = 300


def propose(user: StaffUser, text: str, clock: Clock) -> list[Proposal]:
    now = clock.now().astimezone(COMPANY_ZONE)
    hours = value_at(WORKING_HOURS, now)
    active = modules_on(user)

    def may(command: BarCommand) -> bool:
        return command.module in active and has_permission(user, command.permission)

    def customers(words: tuple[str, ...]) -> list[Named]:
        source = bar_commands.customers
        if source is None or source.module not in active or not has_permission(user, source.view):
            return []
        found = source.find(tuple(sorted({beginning(word) for word in words})))
        best = list(visible(user, found)[: _MOST_CUSTOMERS + 1])
        if len(best) > _MOST_CUSTOMERS:
            # why: somebody as good as the last one may be cut off, so we choose only above them.
            best = [one for one in best if one.points > best[-1].points]
        return [source.named(one) for one in best]

    return understand(
        text,
        World(
            now=now,
            opens=hours.opens,
            closes=hours.closes,
            warning_on=_warning_on,
            verbs=[command.verb for command in bar_commands if may(command)],
            number_of=bar_commands.number_of,
            customers=customers,
            colleagues=_colleagues,
        ),
    )


def _colleagues(verb: Verb) -> list[Named]:
    right = bar_commands.of_kind(verb.kind).somebody_with
    return [Named(one.id, one.name) for one in people_who(right)] if right else []


def _warning_on(day: date) -> Warned | None:
    try:
        holidays = polish_holidays(day.year)
    except UnknownHolidaysError:
        # So far away that it is rather a mistake.
        return Warned.UNSURE
    if day in holidays:
        return Warned.HOLIDAY
    return Warned.WEEKEND if day.weekday() >= Day.SATURDAY else None
