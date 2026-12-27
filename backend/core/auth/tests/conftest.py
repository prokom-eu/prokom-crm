from collections.abc import Iterator

import pytest
import time_machine

from core.auth.tests.builders import NOW


@pytest.fixture
def time() -> Iterator[time_machine.Traveller]:
    """The system clock stands still at NOW; a test moves it with `shift`."""
    with time_machine.travel(NOW, tick=False) as coordinates:
        yield coordinates
