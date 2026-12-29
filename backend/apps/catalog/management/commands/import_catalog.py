"""Reads the starting catalog from a file prepared by hand (docs/07 §2)."""

import json
from argparse import ArgumentParser
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError

from apps.catalog.application.dto import ImportedProduct, Parameter
from apps.catalog.application.errors import InvalidImportError
from apps.catalog.application.products import import_products
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.calendar.clock import SystemClock

_TEXTS = ("key", "name", "vat_rate", "unit", "ean", "maker_symbol", "brand", "category")


class Command(BaseCommand):
    help = "Wczytuje produkty z pliku JSON. Ten sam plik wczytany drugi raz niczego nie dodaje."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("file", type=Path)
        parser.add_argument("--as", dest="email", required=True, help="e-mail wczytującego")

    def handle(self, *_args: Any, **options: Any) -> None:
        person = StaffUser.objects.filter(email=options["email"]).first()
        if person is None:
            raise CommandError("Nie ma takiej osoby.")  # noqa: TRY003 why: one use
        try:
            products = products_from(options["file"].read_text("utf8"))
            ctx = Context.for_person(person, clock=SystemClock())
            result = import_products(ctx, products=products)
        except (OSError, ValueError, InvalidImportError) as error:
            raise CommandError(f"Niczego nie wczytano: {_reason(error)}") from error  # noqa: TRY003 why: one use
        self.stdout.write(
            f"Dodane: {result.added}, już były: {result.skipped}, "
            f"z błędnym EAN: {result.wrong_eans}."
        )


def products_from(text: str) -> list[ImportedProduct]:
    """A list of objects. A field nobody expects is an error, as in the API."""
    rows = json.loads(text)
    if not isinstance(rows, list):
        raise InvalidImportError(row=0, problem="not_a_list")
    return [_product(number, row) for number, row in enumerate(rows, start=1)]


def _product(number: int, row: Any) -> ImportedProduct:
    if not isinstance(row, dict) or not {"key", "name"} <= row.keys():
        raise InvalidImportError(row=number, problem="key_or_name_missing")
    parameters = row.pop("parameters", {})
    if row.keys() - {*_TEXTS} or not isinstance(parameters, dict):
        raise InvalidImportError(row=number, problem="unknown_field")
    texts = {name: str(value) for name, value in row.items()}
    listed = tuple(Parameter(name, str(value)) for name, value in parameters.items())
    return ImportedProduct(**texts, parameters=listed)


def _reason(error: Exception) -> str:
    if isinstance(error, InvalidImportError):
        return f"wiersz {error.details['row']}, {error.details['problem']}"
    return type(error).__name__
