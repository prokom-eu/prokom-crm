"""Practice price list for local work (`make seed`). Every amount is made up."""

from decimal import Decimal
from typing import Any

from django.core.management.base import BaseCommand, CommandError

from apps.catalog.models import ServiceItem, ServiceRate
from core.auth.management.commands.seed_demo import PEOPLE, is_local_work
from core.auth.models import StaffUser
from core.calendar.business_calendar import company_day
from core.calendar.clock import SystemClock
from core.domain.lines import BusinessLine
from core.permissions.roles import Role

# Name, unit, line, price, cost, minutes.
SERVICES = (
    ("Dojazd do klienta", "wyjazd", None, "60.00", "24.00", 30),
    ("Godzina pracy", "godzina", None, "150.00", "62.00", 60),
    ("Fiskalizacja kasy", "szt.", BusinessLine.BUSINESS, "250.00", "70.00", 90),
    ("Szkolenie z obsługi", "godzina", BusinessLine.BUSINESS, "180.00", "62.00", 60),
    ("Montaż kamery", "punkt", BusinessLine.INSTALLATIONS, "290.00", "118.00", 120),
    ("Konfiguracja sieci Wi-Fi", "usługa", BusinessLine.INSTALLATIONS, "320.00", "95.00", 120),
    ("Przeniesienie danych", "komputer", BusinessLine.SHOPS, "149.00", "50.00", 60),
)


class Command(BaseCommand):
    help = "Zakłada zmyślony Cennik usług. Działa tylko lokalnie, po `seed_demo`."

    def handle(self, *_args: Any, **_options: Any) -> None:
        owner = StaffUser.objects.filter(email=PEOPLE[Role.OWNER][0]).first()
        if not is_local_work() or owner is None:
            raise CommandError("Zmyślony cennik jest tylko do pracy lokalnej, po seed_demo.")  # noqa: TRY003 why: one use
        now = SystemClock().now()
        for name, unit, line, net, cost, minutes in SERVICES:
            if ServiceItem.objects.filter(name=name).exists():
                continue
            service = ServiceItem.objects.create(
                name=name, unit=unit, line=line or "", vat_rate="23", created_at=now
            )
            ServiceRate.objects.create(
                service=service,
                net=Decimal(net),
                cost_net=Decimal(cost),
                minutes=minutes,
                is_example=True,
                valid_from=company_day(now),
                added_by=owner,
                added_at=now,
            )
        self.stdout.write(f"Usługi w cenniku: {ServiceItem.objects.count()}")
