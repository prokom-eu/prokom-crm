"""System check: a command with an unknown right would be offered to nobody, or to everybody."""

from typing import Any

from django.core.checks import CheckMessage, Error, Tags, register

from core.command.registry import bar_commands
from core.modules.application.declared import undeclared
from core.modules.registry import UnknownModuleError, modules
from core.permissions.registry import registry


@register(Tags.security)
def commands_are_complete(**_kwargs: Any) -> list[CheckMessage]:
    missing = [
        f"„{command.verb.kind}”: nieznane prawo „{code}”"
        for command in bar_commands
        for code in filter(None, (command.permission, command.somebody_with))
        if code not in registry
    ]
    for command in bar_commands:
        try:
            modules.get(command.module)
        except UnknownModuleError:
            missing.append(f"„{command.verb.kind}”: nieznany moduł „{command.module}”")
    if source := bar_commands.customers:
        missing += undeclared(source.model, module=source.module, permissions=(source.view,))
    return [Error(f"Polecenie paska {one}.", id="core_command.E001") for one in missing]
