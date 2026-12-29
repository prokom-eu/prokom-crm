"""Several people at once, each with a connection of their own."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.db import connection


def at_the_same_moment(*actions: Callable[[], object]) -> list[object]:
    """What each of them returned or raised."""
    start = Barrier(len(actions), timeout=5)

    def run(action: Callable[[], object]) -> object:
        try:
            connection.ensure_connection()
            start.wait()
            return action()
        except Exception as error:  # noqa: BLE001 why: the test looks at every error
            return error
        finally:
            connection.close()

    with ThreadPoolExecutor(len(actions)) as pool:
        return list(pool.map(run, actions))
