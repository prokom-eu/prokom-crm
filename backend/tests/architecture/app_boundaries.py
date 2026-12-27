"""Finds imports that reach into another app past its `application` package (docs/03 §3)."""

import ast
from collections.abc import Iterator
from pathlib import Path

PUBLIC_LAYER = "application"


def boundary_violations(apps: Path) -> list[str]:
    return sorted(
        f"{file.relative_to(apps).as_posix()}: {target}"
        for file in apps.rglob("*.py")
        for target in _imported_modules(file, apps)
        if _crosses_boundary(file.relative_to(apps).parts[0], target)
    )


def _crosses_boundary(owner: str, target: str) -> bool:
    match target.split("."):
        case ["apps", app, *rest] if app != owner:
            return not rest or rest[0] != PUBLIC_LAYER
        case _:
            return False


def _imported_modules(file: Path, apps: Path) -> Iterator[str]:
    package = ("apps", *file.relative_to(apps).parent.parts)
    for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            # why: a relative import names its base by dots, one dot being the current package.
            base = package[: len(package) - node.level + 1] if node.level else ()
            source = ".".join((*base, *filter(None, [node.module])))
            yield from (f"{source}.{alias.name}" for alias in node.names)
