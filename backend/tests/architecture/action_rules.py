"""Every change of an app is an action (ADR 0002, docs/05 §4).

An action written past these rules would have no right to check, no event and no entry in the
registry, so the tests that run over the registry would not notice it.
"""

import ast
from collections.abc import Iterator
from pathlib import Path
from typing import TypeIs

from tests.architecture.app_boundaries import imports

ACTIONS = ("application", "commands")
REACTIONS = ("application", "reactions")
# Building a context by hand could turn an agent into a person.
FORBIDDEN_CALLS = {"Context", "Run", "for_person", "for_reaction"}


def action_violations(backend: Path) -> list[str]:
    found = [f"{module}: {problem}" for module, problem in _problems(backend)]
    found += [
        f"{module}: changes models without an action"
        for module, target in imports(backend)
        if _goes_around_actions(module.split("."), target.split("."))
    ]
    return sorted(found)


def _problems(backend: Path) -> Iterator[tuple[str, str]]:
    for file in (backend / "apps").rglob("*.py"):
        app, *place = file.relative_to(backend / "apps").with_suffix("").parts
        if "tests" in place:
            continue
        module = ".".join(("apps", app, *place))
        tree = ast.parse(file.read_text(encoding="utf-8"))
        yield from ((module, problem) for problem in _in_file(tree, tuple(place)))


def _in_file(tree: ast.Module, place: tuple[str, ...]) -> Iterator[str]:
    declared = {node.name for node in ast.walk(tree) if _is_function(node) and _is_action(node)}
    if place == ACTIONS:
        public = {node.name for node in tree.body if _is_function(node) and node.name[0] != "_"}
        yield from (f"{name} is not an action" for name in public - declared)
    else:
        yield from (f"{name} is an action outside commands.py" for name in declared)
    if place[:1] == ACTIONS[:1]:
        called = {_name(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)}
        allowed = {"for_reaction"} if place == REACTIONS else set()
        yield from (f"calls {name}" for name in (called & FORBIDDEN_CALLS) - allowed)


def _is_function(node: ast.AST) -> TypeIs[ast.FunctionDef | ast.AsyncFunctionDef]:
    return isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)


def _is_action(function: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    return any(
        _name(decorator.func) == "command"
        for decorator in function.decorator_list
        if isinstance(decorator, ast.Call)
    )


def _name(node: ast.expr) -> str:
    match node:
        case ast.Name(id=name) | ast.Attribute(attr=name):
            return name
        case _:
            return ""


def _goes_around_actions(module: list[str], target: list[str]) -> bool:
    match module, target:
        case (
            ["apps", owner, "api", *_] | ["apps", owner, "application", "reactions"],
            ["apps", app, "models", *_],
        ):
            return owner == app
        case _:
            return False
