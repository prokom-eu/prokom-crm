"""A sentence of this person: only commands, customers and colleagues that they may use."""

from calendar import Day
from datetime import date

from core.auth.models import StaffUser
from core.calendar.business_calendar import COMPANY_ZONE
from core.calendar.holidays import polish_holidays
from core.command.domain.sentence import Named, Proposal, Verb, Warned, World, understand
from core.command.registry import BarCommand, bar_commands
from core.domain.clock import Clock
from core.modules.application.queries import modules_on
from core.permissions.application.access import has_permission
from core.permissions.application.records import visible
from core.permissions.application.team import people_who
from core.settings.application.company import WORKING_HOURS
from core.settings.application.queries import value_at

_FIRST_LETTERS = 3
# why: "pen" begins the names of half of the customers here. Whoever is further has to be typed
# with one more word.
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
        found = source.find(tuple(sorted({word[:_FIRST_LETTERS] for word in words})))
        return [source.named(one) for one in visible(user, found)[:_MOST_CUSTOMERS]]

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
    if day in polish_holidays(day.year):
        return Warned.HOLIDAY
    return Warned.WEEKEND if day.weekday() >= Day.SATURDAY else None
