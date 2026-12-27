"""Time budget of tests (docs/11 §3).

The hard limit of 5 seconds comes from `timeout` in pyproject.toml and pytest-timeout. Tests marked
`slow` run after the merge, outside pull requests, so they get a longer limit instead of none.
"""

import pytest

SLOW_LIMIT_SECONDS = 120


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        if item.get_closest_marker("slow") and not item.get_closest_marker("timeout"):
            item.add_marker(pytest.mark.timeout(SLOW_LIMIT_SECONDS))
