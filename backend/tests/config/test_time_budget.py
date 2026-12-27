"""KA7: a test without the `slow` marker has a hard limit; a slow one gets a longer limit."""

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

SLEEPING_FIXTURE = """
    import time
    import pytest

    @pytest.fixture{scope}
    def slow_setup():
        time.sleep(0.4)

    {marker}
    def test_uses_it(slow_setup):
        pass
"""

type RunSleepingTest = Callable[..., pytest.RunResult]


@pytest.fixture
def run_sleeping_test(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> RunSleepingTest:
    monkeypatch.setenv("PYTHONPATH", str(BACKEND))
    monkeypatch.delenv("DJANGO_SETTINGS_MODULE", raising=False)
    pytester.makeini("[pytest]\ntimeout = 0.2\ntimeout_func_only = true\nmarkers = slow\n")

    def run(marker: str, source: str = SLEEPING_TEST, scope: str = "") -> pytest.RunResult:
        pytester.makepyfile(source.format(marker=marker, scope=scope))
        return pytester.runpytest_subprocess(
            "-p", "tests.plugins.time_budget", "-p", "no:django", "-p", "no:cacheprovider"
        )

    return run


def test_limit_of_five_seconds_is_on_in_this_very_run(pytestconfig: pytest.Config) -> None:
    assert float(pytestconfig.getini("timeout")) == 5
    assert pytestconfig.pluginmanager.hasplugin("tests.plugins.time_budget")


def test_unmarked_test_over_the_limit_fails(run_sleeping_test: RunSleepingTest) -> None:
    result = run_sleeping_test("")

    assert result.ret != 0
    assert "Timeout" in result.stdout.str() + result.stderr.str()


def test_slow_test_may_exceed_the_limit(run_sleeping_test: RunSleepingTest) -> None:
    result = run_sleeping_test("@pytest.mark.slow")

    result.assert_outcomes(passed=1)


def test_slow_preparation_fails_the_test_too(run_sleeping_test: RunSleepingTest) -> None:
    result = run_sleeping_test("", SLEEPING_FIXTURE)

    result.assert_outcomes(errors=1)


def test_shared_preparation_is_not_the_time_of_a_test(run_sleeping_test: RunSleepingTest) -> None:
    result = run_sleeping_test("", SLEEPING_FIXTURE, '(scope="session")')

    result.assert_outcomes(passed=1)


def test_own_longer_limit_without_the_slow_marker_is_refused(
    run_sleeping_test: RunSleepingTest,
) -> None:
    result = run_sleeping_test("@pytest.mark.timeout(60)")

    assert result.ret != 0
    assert "slow" in result.stdout.str() + result.stderr.str()
