"""Only `apps/ai_gateway` talks to a model (docs/10 §3)."""

import ast
from collections.abc import Iterator
from pathlib import Path

from tests.architecture.app_boundaries import imports

GATEWAY = "apps.ai_gateway"
ADAPTERS = f"{GATEWAY}.infrastructure"
CONTAINER = "config.container"
# Makes the content of a question; built by hand, it would go around the filter.
UNFILTERED = {"Prompt", "ai_model"}
LIBRARIES = {
    "anthropic",
    "claude_agent_sdk",
    "cohere",
    "google.generativeai",
    "google.genai",
    "groq",
    "huggingface_hub",
    "langchain",
    "langchain_core",
    "langgraph",
    "litellm",
    "llama_index",
    "mistralai",
    "ollama",
    "openai",
    "pydantic_ai",
    "transformers",
}


def ai_exits(backend: Path) -> list[str]:
    return sorted({*_libraries(backend), *_unfiltered(backend)})


def _libraries(backend: Path) -> Iterator[str]:
    for module, target in imports(backend):
        used = {name for name in LIBRARIES if f"{target}.".startswith(f"{name}.")}
        if used and not f"{module}.".startswith(f"{ADAPTERS}."):
            yield f"{module}: {used.pop()} outside the adapters of the gateway"


def _unfiltered(backend: Path) -> Iterator[str]:
    for package in ("core", "apps", "config"):
        for file in (backend / package).rglob("*.py"):
            module = ".".join(file.relative_to(backend).with_suffix("").parts)
            if module == f"{GATEWAY}.application.gateway" or ".tests." in module:
                continue
            tree = ast.parse(file.read_text(encoding="utf-8"))
            called = {_name(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)}
            yield from (f"{module}: calls {name}" for name in called & UNFILTERED)


def _name(node: ast.expr) -> str:
    match node:
        case ast.Name(id=name) | ast.Attribute(attr=name):
            return name
        case _:
            return ""
