"""An ordinary day of a made-up company for local work (`make seed`), after `seed_demo`."""

from typing import Any

from django.core.management.base import BaseCommand, CommandError

from apps.today.practice.cases import BOSS, CASES, SELLER
from apps.today.practice.customers import CUSTOMERS
from apps.today.practice.filling import NotLocalWorkError, fill
from apps.today.practice.moments import PracticeDay
from apps.today.practice.work import COMMENTS, DRAFTS, PROMISES, TASKS
from core.auth.management.commands.seed_demo import PEOPLE
from core.auth.models import StaffUser
from core.calendar.clock import SystemClock
from core.settings.application.company import company_calendar


class Command(BaseCommand):
    help = "Zakłada zmyślonych klientów, sprawy, zadania i szkice. Działa tylko lokalnie."

    def handle(self, *_args: Any, **_options: Any) -> None:
        accounts = {role: PEOPLE[role][0] for role in (BOSS, SELLER)}
        people = {
            role: person
            for role, email in accounts.items()
            if (person := StaffUser.objects.filter(email=email, role=role, is_active=True).first())
        }
        if people.keys() != accounts.keys():
            raise CommandError("Brakuje czynnych kont ćwiczebnych szefa i handlowca: seed_demo.")  # noqa: TRY003 why: one use
        try:
            is_new = fill(people, PracticeDay(SystemClock().now(), company_calendar()))
        except NotLocalWorkError as error:
            raise CommandError("Zmyślony dzień pracy jest tylko do pracy lokalnej.") from error  # noqa: TRY003 why: one use
        if not is_new:
            self.stdout.write("Zmyślony dzień pracy już jest, nic nie zmieniam.")
            return
        self.stdout.write(
            f"Klienci: {len(CUSTOMERS)}, sprawy: {len(CASES)}, szkice: {len(DRAFTS)}, "
            f"zadania: {len(TASKS)}, obietnice: {len(PROMISES)}, komentarze: {len(COMMENTS)}"
        )
