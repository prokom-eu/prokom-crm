"""Import rules that import-linter cannot express (docs/03 §3).

Its contracts name the layers, so a module outside them (`services.py`, `signals.py`) escapes.
These rules look at every file instead.
"""

import ast
from collections.abc import Iterator
from pathlib import Path

PUBLIC_LAYER = "application"
CONTAINER = "config.container"
ROOT_PACKAGES = ("core", "apps", "config")


def boundary_violations(backend: Path) -> list[str]:
    """Imports that reach into another app past its `application` package."""
    return sorted(
        f"{module}: {target}"
        for module, target in _imports(backend)
        if _crosses_boundary(module.split("."), target.split("."))
    )


def adapter_violations(backend: Path) -> list[str]:
    """Imports of adapters, or of the container, from places that should not know them."""
    return sorted(
        f"{module}: {target}"
        for module, target in _imports(backend)
        if _reaches_adapter(module, target.split(".")) or _reaches_container(module, target)
    )


def _crosses_boundary(module: list[str], target: list[str]) -> bool:
    match module, target:
        case ["apps", owner, *_], ["apps", app, *rest] if app != owner:
            return not rest or rest[0] != PUBLIC_LAYER
        case _:
            return False


def _reaches_adapter(module: str, target: list[str]) -> bool:
    match target:
        case ["apps" | "core" as root, owner, "infrastructure", *_]:
            own_adapters = f"{root}.{owner}.infrastructure"
            return module != CONTAINER and not f"{module}.".startswith(f"{own_adapters}.")
        case _:
            return False


def _reaches_container(module: str, target: str) -> bool:
    if not f"{target}.".startswith(f"{CONTAINER}."):
        return False
    match module.split("."):
        case ["core", "application", *_] | ["core" | "apps", _, "application", *_]:
            return False
        case ["core" | "apps", _, *_]:
            return True
        case _:
            return False


def _imports(backend: Path) -> Iterator[tuple[str, str]]:
    for package in ROOT_PACKAGES:
        for file in (backend / package).rglob("*.py"):
            parts = file.relative_to(backend).with_suffix("").parts
            module = parts[:-1] if parts[-1] == "__init__" else parts
            for target in _imported_modules(file, parts[:-1]):
                yield ".".join(module), target


def _imported_modules(file: Path, package: tuple[str, ...]) -> Iterator[str]:
    for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            # why: a relative import names its base by dots, one dot being the current package.
            base = package[: len(package) - node.level + 1] if node.level else ()
            source = ".".join((*base, *filter(None, [node.module])))
            yield from (f"{source}.{alias.name}" for alias in node.names)
