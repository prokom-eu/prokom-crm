"""Only `apps/ai_gateway` talks to a model, and only about what its filter has seen (docs/10 §3)."""

import ast
from collections.abc import Iterator
from pathlib import Path

from tests.architecture.app_boundaries import ROOT_PACKAGES, imports

ADAPTERS = "apps.ai_gateway.infrastructure"
GATEWAY = "apps.ai_gateway.application.gateway"
# The made-up mails are in the public repository, so this file may call them public.
EXAMPLES = "apps.ai_gateway.application.quality"
# Makes the content of a question, or reaches the model; by hand, both go around the filter.
PROMPT, MODEL, SETTING = "Prompt", "ai_model", "AI_MODEL_ADAPTER"
# Also platforms that lead to models of many providers.
LIBRARIES = (
    "anthropic",
    "azure",
    "boto3",
    "botocore",
    "claude_agent_sdk",
    "cohere",
    "google",
    "groq",
    "huggingface_hub",
    "litellm",
    "llama_index",
    "mistralai",
    "ollama",
    "openai",
    "pydantic_ai",
    "transformers",
    "vertexai",
)
FAMILIES = ("langchain", "langgraph")
# With these anybody could ask a provider without its library.
NETWORK = ("aiohttp", "http.client", "httpx", "requests", "urllib.request", "urllib3")


def ai_exits(backend: Path) -> list[str]:
    return sorted({*_libraries(backend), *_shortcuts(backend)})


def _libraries(backend: Path) -> Iterator[str]:
    for module, target in imports(backend):
        if _is_test(module):
            continue
        if _is_ai(target) and not _is_in(module, ADAPTERS):
            yield f"{module}: {target.split('.')[0]} outside the adapters of the gateway"
        if any(_is_in(target, name) for name in NETWORK) and ".infrastructure" not in module:
            yield f"{module}: network outside an adapter"


def _shortcuts(backend: Path) -> Iterator[str]:
    for package in ROOT_PACKAGES:
        for file in (backend / package).rglob("*.py"):
            module = ".".join(file.relative_to(backend).with_suffix("").parts)
            if not _is_test(module):
                tree = ast.parse(file.read_text(encoding="utf-8"))
                for node in ast.walk(tree):
                    yield from (f"{module}: {problem}" for problem in _problems(module, node))


def _problems(module: str, node: ast.AST) -> Iterator[str]:
    match node:
        case ast.ImportFrom(names=names) if any(one.name in {PROMPT, MODEL} for one in names):
            if module != GATEWAY and not _is_in(module, ADAPTERS):
                yield "reaches for the model around the gateway"
        case ast.Attribute(attr=name) if name in {PROMPT, MODEL} and module != GATEWAY:
            yield "reaches for the model around the gateway"
        case ast.Attribute(attr=name) | ast.Constant(value=name) if name == SETTING:
            if not _is_in(module, "config"):
                yield "reads the setting of the provider"
        case ast.Call(func=function, args=args, keywords=keywords):
            named = {one.arg: one.value for one in keywords}
            yield from _in_call(module, _name(function), args, named)


def _in_call(
    module: str, name: str, args: list[ast.expr], named: dict[str | None, ast.expr]
) -> Iterator[str]:
    first = args[0] if args else None
    match name:
        case "import_module" | "import_string" | "__import__":
            if isinstance(first, ast.Constant) and _is_ai(str(first.value)):
                yield "loads a library of a provider by its name"
        case "Question" if not _is_fixed(named.get("instruction")):
            yield "the instruction is not a constant, so it could carry data past the filter"
        case "Form" if not _is_fixed(named.get("fields", first)):
            yield "the form is not a constant, so it could carry data past the filter"
        case "ForeignText" if module != EXAMPLES and not _is_confidential(named.get("data_class")):
            yield "calls a foreign text less secret than confidential"


def _is_fixed(value: ast.expr | None) -> bool:
    """A text written in the code, or the name of a constant of a module."""
    match value:
        case ast.Constant():
            return True
        case ast.Name(id=name):
            return name.isupper()
        case _:
            return False


def _is_confidential(value: ast.expr | None) -> bool:
    return isinstance(value, ast.Attribute) and value.attr in {"CONFIDENTIAL", "NEVER_FOR_AI"}


def _is_ai(target: str) -> bool:
    top = target.split(".", maxsplit=1)[0]
    return top in LIBRARIES or top.startswith(FAMILIES)


def _is_in(module: str, package: str) -> bool:
    return f"{module}.".startswith(f"{package}.")


def _is_test(module: str) -> bool:
    return ".tests" in module


def _name(node: ast.expr) -> str:
    match node:
        case ast.Name(id=name) | ast.Attribute(attr=name):
            return name
        case _:
            return ""
