"""Time budget of tests (docs/11 §3).

The hard limit of 5 seconds comes from `timeout` in pyproject.toml and pytest-timeout, which stops
the test function. Preparation is measured here, per fixture: shared fixtures (the database) are
not the time of one test, so they are left out. Tests marked `slow` run after the merge, outside
pull requests, so they get a longer limit instead of none.
"""

import time
from collections.abc import Generator
from typing import Any

import pytest

SLOW_LIMIT_SECONDS = 120


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        if item.get_closest_marker("slow"):
            if not item.get_closest_marker("timeout"):
                item.add_marker(pytest.mark.timeout(SLOW_LIMIT_SECONDS))
        elif item.get_closest_marker("timeout"):
            message = f"{item.nodeid}: only a test marked `slow` may set its own time limit"
            raise pytest.UsageError(message)


@pytest.hookimpl(wrapper=True)
def pytest_fixture_setup(
    fixturedef: pytest.FixtureDef[Any], request: pytest.FixtureRequest
) -> Generator[None, object, object]:
    started = time.perf_counter()
    result = yield
    elapsed = time.perf_counter() - started
    limit = float(request.config.getini("timeout"))
    measured = fixturedef.scope == "function" and not request.node.get_closest_marker("slow")
    if measured and elapsed > limit:
        pytest.fail(
            f"Timeout: fixture {fixturedef.argname} took {elapsed:.1f} s, limit {limit:g} s"
        )
    return result
