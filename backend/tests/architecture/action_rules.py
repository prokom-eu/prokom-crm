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
# Views for programs. Elsewhere a view could act with rights that the person does not have.
MACHINES = ("api", "machine_views")
SCHEDULE = ("tasks",)
# why: `make seed` does what two practice people would do on the screens, and there is no request to
# take a person from. One file, only `for_person`; only its command may use it, and the command
# refuses to work anywhere but on a local database.
PRACTICE = "apps.today.practice.filling"
PRACTICE_PACKAGE = "apps.today.practice"
PRACTICE_COMMAND = "apps.today.management.commands.seed_day"
# The command and the helpers of its tests lead to the same data, so nobody may import them either.
WAYS_TO_PRACTICE = (PRACTICE_PACKAGE, PRACTICE_COMMAND, "apps.today.tests")
# Building a context by hand could turn an agent into a person, or a person into an automation.
CONTEXTS = {"Context", "Run", "for_person", "for_reaction", "for_schedule", "for_service"}


def action_violations(backend: Path) -> list[str]:
    found = [f"{module}: {problem}" for module, problem in _problems(backend)]
    # why once: it reads every file, and a busy computer has five seconds for the whole test.
    known = [*imports(backend)]
    found += [
        f"{module}: changes models without an action"
        for module, target in known
        if _goes_around_actions(module.split("."), target.split("."))
    ]
    found += [
        f"{module}: uses the practice data"
        for module, target in known
        if any(_is_in(way, target) for way in WAYS_TO_PRACTICE) and not _may_use_practice(module)
    ]
    return sorted(found)


def _may_use_practice(module: str) -> bool:
    is_test = module.startswith("apps.today.tests.")
    return module == PRACTICE_COMMAND or is_test or _is_in(PRACTICE_PACKAGE, module)


def _is_in(package: str, module: str) -> bool:
    return f"{module}.".startswith(f"{package}.")


def _problems(backend: Path) -> Iterator[tuple[str, str]]:
    for file in (backend / "apps").rglob("*.py"):
        app, *place = file.relative_to(backend / "apps").with_suffix("").parts
        if "tests" in place:
            continue
        module = ".".join(("apps", app, *place))
        tree = ast.parse(file.read_text(encoding="utf-8"))
        yield from ((module, problem) for problem in _in_file(tree, tuple(place)))
        made = {name for node in ast.walk(tree) for name in _ways_to_a_context(node)}
        allowed = {"for_person"} if module == PRACTICE else _contexts_allowed_in(tuple(place))
        yield from ((module, f"makes a context by {name}") for name in made - allowed)


def _in_file(tree: ast.Module, place: tuple[str, ...]) -> Iterator[str]:
    functions = [node for node in ast.walk(tree) if _is_function(node)]
    declared = {node.name for node in functions if _is_declared_by("command", node)}
    if place == ACTIONS:
        public = {node.name for node in tree.body if _is_function(node) and node.name[0] != "_"}
        yield from (f"{name} is not an action" for name in public - declared)
    else:
        yield from (f"{name} is an action outside commands.py" for name in declared)
    if place != REACTIONS:
        reactions = [node.name for node in functions if _is_declared_by("subscriber", node)]
        yield from (f"{name} is a reaction outside reactions.py" for name in reactions)


def _ways_to_a_context(node: ast.AST) -> set[str]:
    """`Context` alone is often only a type, so it counts when it is called.

    The other names count everywhere: `make = Context.for_service` is one step from a call.
    """
    match node:
        case ast.Call(func=ast.expr() as called) if _name(called) in {"Context", "Run"}:
            return {_name(called)}
        case ast.Attribute(attr=name) if name in CONTEXTS - {"Context", "Run"}:
            return {name}
        case _:
            return set()


def _contexts_allowed_in(place: tuple[str, ...]) -> set[str]:
    if place == REACTIONS:
        return {"for_reaction"}
    if place == MACHINES:
        return {"for_service"}
    if place == SCHEDULE:
        return {"for_schedule"}
    return {"for_person"} if place[:1] == ("api",) else set()


def _is_function(node: ast.AST) -> TypeIs[ast.FunctionDef | ast.AsyncFunctionDef]:
    return isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)


def _is_declared_by(name: str, function: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    return any(
        _name(decorator.func) == name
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
        case ["apps", owner, "api", *_], ["apps", app, "models", *_]:
            return owner == app
        # why: also models of the core, because an account is a record like any other.
        case ["apps", _, "application", "reactions", *_], [*_, "models"] | [*_, "models", _]:
            return True
        # why: a task only starts actions. From a view it would lend the rights of the schedule.
        case ["apps", _, "tasks"], [*_, "models"] | [*_, "models", _]:
            return True
        case ["apps", _, "api", *_], ["apps", _, "tasks", *_]:
            return True
        case _:
            return False
