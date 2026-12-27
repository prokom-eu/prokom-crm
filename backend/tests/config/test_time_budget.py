"""KA7: a test without the `slow` marker has a hard limit; a slow one gets a longer limit."""

import tomllib
from collections.abc import Callable
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2]
SLEEPING_TEST = """
    import time
    import pytest

    {marker}
    def test_sleeps():
        time.sleep(0.4)
"""

type RunSleepingTest = Callable[[str], pytest.RunResult]


@pytest.fixture
def run_sleeping_test(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> RunSleepingTest:
    monkeypatch.setenv("PYTHONPATH", str(BACKEND))
    monkeypatch.delenv("DJANGO_SETTINGS_MODULE", raising=False)
    pytester.makeini("[pytest]\ntimeout = 0.2\ntimeout_func_only = true\nmarkers = slow\n")

    def run(marker: str) -> pytest.RunResult:
        pytester.makepyfile(SLEEPING_TEST.format(marker=marker))
        return pytester.runpytest_subprocess(
            "-p", "tests.plugins.time_budget", "-p", "no:django", "-p", "no:cacheprovider"
        )

    return run


def test_configured_limit_is_five_seconds() -> None:
    config = tomllib.loads((BACKEND / "pyproject.toml").read_text(encoding="utf-8"))

    assert config["tool"]["pytest"]["ini_options"]["timeout"] == 5


def test_unmarked_test_over_the_limit_fails(run_sleeping_test: RunSleepingTest) -> None:
    result = run_sleeping_test("")

    assert result.ret != 0
    assert "Timeout" in result.stdout.str() + result.stderr.str()


def test_slow_test_may_exceed_the_limit(run_sleeping_test: RunSleepingTest) -> None:
    result = run_sleeping_test("@pytest.mark.slow")

    result.assert_outcomes(passed=1)
