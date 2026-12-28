"""Time budget of tests (docs/11 §3).

The hard limit of 5 seconds comes from `timeout` in pyproject.toml and pytest-timeout, which stops
the test function. Preparation is measured here, per fixture: shared fixtures (the database) are
not the time of one test, so they are left out, also when a fixture of one test is the first to
ask for them. Tests marked `slow` run after the merge, outside pull requests, so they get a
longer limit instead of none.
"""

import time
from collections.abc import Generator
from typing import Any

import pytest

SLOW_LIMIT_SECONDS = 120
_SHARED_SECONDS = pytest.StashKey[float]()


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
    stash = request.config.stash
    shared_before = stash.get(_SHARED_SECONDS, 0.0)
    started = time.perf_counter()
    result = yield
    elapsed = time.perf_counter() - started
    if fixturedef.scope != "function":
        # why: not `+=`, because `elapsed` already holds shared fixtures started inside this one.
        stash[_SHARED_SECONDS] = shared_before + elapsed
        return result
    own = elapsed - (stash.get(_SHARED_SECONDS, 0.0) - shared_before)
    limit = float(request.config.getini("timeout"))
    if own > limit and not request.node.get_closest_marker("slow"):
        pytest.fail(f"Timeout: fixture {fixturedef.argname} took {own:.1f} s, limit {limit:g} s")
    return result
