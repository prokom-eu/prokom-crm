from django.db.models import Model

from core.modules.registry import UnknownModuleError, modules
from core.permissions.application.records import MissingRecordRuleError, record_rules
from core.permissions.registry import registry


def undeclared(model: type[Model], *, module: str, permissions: tuple[str, ...]) -> list[str]:
    """What a registration names and nobody has declared. For checks that run at the start."""
    missing = [f"prawo „{code}”" for code in permissions if code not in registry]
    try:
        modules.get(module)
    except UnknownModuleError:
        missing.append(f"moduł „{module}”")
    try:
        record_rules.get(model)
    except MissingRecordRuleError:
        missing.append(f"reguła rekordu dla {model.__name__}")
    return missing
