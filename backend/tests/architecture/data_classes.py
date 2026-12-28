"""Every field of our models says how secret it is (docs/05 §5)."""

from collections.abc import Iterable

from django.apps import apps
from django.db.models import Model

from core.dataclass.fields import class_of

HOW_TO_FIX = "brak klasy danych; otocz pole funkcją z core/dataclass/fields.py"
# Django makes this table itself, so its fields are nowhere in the code.
MADE_BY_DJANGO = (
    "brak klasy danych; zadeklaruj własny model pośredni (`through`) i oznacz jego pola"
)


def our_models() -> list[type[Model]]:
    """Without the tables of Django, which we cannot annotate; no exit lets their fields out."""
    return [
        model
        for model in apps.get_models(include_auto_created=True)
        if model._meta.app_config and model._meta.app_config.name.split(".")[0] in {"core", "apps"}
    ]


def fields_without_a_class(models: Iterable[type[Model]]) -> list[str]:
    return [
        f"{model.__module__}.{model.__qualname__}.{field.name}: "
        f"{MADE_BY_DJANGO if model._meta.auto_created else HOW_TO_FIX}"
        for model in models
        for field in model._meta.concrete_fields
        if class_of(field) is None
    ]
