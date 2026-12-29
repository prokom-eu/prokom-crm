"""Practice products and price list for local work (`make seed`). Every amount is made up."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from django.core.management.base import BaseCommand, CommandError

from apps.catalog.domain.ean import Ean
from apps.catalog.domain.kinds import PriceSource, ProductSource
from apps.catalog.models import (
    Bundle,
    BundleItem,
    Product,
    PurchasePrice,
    ServiceItem,
    ServiceRate,
)
from core.auth.management.commands.seed_demo import PEOPLE, is_local_work
from core.auth.models import StaffUser
from core.calendar.business_calendar import company_day
from core.calendar.clock import SystemClock
from core.domain.lines import BusinessLine
from core.domain.text import plain_text
from core.permissions.roles import Role

# Name, description, unit, line, price, cost, minutes.
SERVICES = (
    ("Dojazd do klienta", "do 20 km", "wyjazd", None, "60.00", "24.00", 30),
    ("Godzina pracy", "u klienta albo zdalnie", "godzina", None, "150.00", "62.00", 60),
    (
        "Fiskalizacja kasy",
        "z wpisem do książki",
        "sztuka",
        BusinessLine.BUSINESS,
        "250.00",
        "70.00",
        90,
    ),
    ("Szkolenie z obsługi", "", "godzina", BusinessLine.BUSINESS, "180.00", "62.00", 60),
    (
        "Montaż kamery",
        "przewód do 30 m i złącza",
        "punkt",
        BusinessLine.INSTALLATIONS,
        "290.00",
        "118.00",
        120,
    ),
    (
        "Konfiguracja sieci Wi-Fi",
        "do 4 punktów dostępowych",
        "usługa",
        BusinessLine.INSTALLATIONS,
        "320.00",
        "95.00",
        120,
    ),
    (
        "Przeniesienie danych",
        "na nowy komputer",
        "komputer",
        BusinessLine.SHOPS,
        "149.00",
        "50.00",
        60,
    ),
)
# Name, brand, symbol, category, EAN (the last one has a mistake on purpose), purchase price.
PRODUCTS = (
    ("Router Wi-Fi 6 ćwiczebny", "Zmyślona", "RT-600", "Sieci", "5901234123457", "210.00"),
    ("Kamera zewnętrzna ćwiczebna", "Zmyślona", "KZ-4", "Monitoring", "", "165.00"),
    ("Kasa fiskalna ćwiczebna", "Próbna", "KF-1", "Kasy", "5901234123458", "890.00"),
)
BUNDLE = ("Kasa na start", "Kasa fiskalna ćwiczebna", "Fiskalizacja kasy")


class Command(BaseCommand):
    help = "Zakłada zmyślony Cennik usług. Działa tylko lokalnie, po `seed_demo`."

    def handle(self, *_args: Any, **_options: Any) -> None:
        owner = StaffUser.objects.filter(email=PEOPLE[Role.OWNER][0]).first()
        if not is_local_work() or owner is None:
            raise CommandError("Zmyślony cennik jest tylko do pracy lokalnej, po seed_demo.")  # noqa: TRY003 why: one use
        now = SystemClock().now()
        for name, description, unit, line, net, cost, minutes in SERVICES:
            if ServiceItem.objects.filter(name=name).exists():
                continue
            service = ServiceItem.objects.create(
                name=name,
                description=description,
                unit=unit,
                line=line or "",
                vat_rate="23",
                created_at=now,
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
        _add_products(owner, now)
        self.stdout.write(
            f"Usługi: {ServiceItem.objects.count()}, produkty: {Product.objects.count()}"
        )


def _add_products(owner: StaffUser, now: datetime) -> None:
    for name, brand, symbol, category, typed, net in PRODUCTS:
        if Product.objects.filter(name=name).exists():
            continue
        ean = Ean.read(typed)
        product = Product.objects.create(
            name=name,
            brand=brand,
            maker_symbol=symbol,
            category=category,
            ean=ean.value,
            ean_is_valid=ean.is_valid,
            vat_rate="23",
            unit="szt.",
            source=ProductSource.MANUAL,
            search_text=plain_text(f"{name} {brand} {symbol}"),
            created_at=now,
        )
        PurchasePrice.objects.create(
            product=product,
            supplier="Hurtownia Ćwiczebna",
            net=Decimal(net),
            source=PriceSource.MANUAL,
            valid_from=company_day(now),
            added_by=owner,
            added_at=now,
        )
    name, product_name, service_name = BUNDLE
    if not Bundle.objects.filter(name=name).exists():
        bundle = Bundle.objects.create(name=name, created_at=now)
        things = {
            "product": Product.objects.filter(name=product_name).first(),
            "service": ServiceItem.objects.filter(name=service_name).first(),
        }
        for position, (kind, thing) in enumerate(things.items(), start=1):
            BundleItem.objects.create(bundle=bundle, position=position, quantity=1, **{kind: thing})
