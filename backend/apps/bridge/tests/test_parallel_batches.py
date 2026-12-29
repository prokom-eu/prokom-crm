"""The program repeats a batch while the first attempt is still being saved (KA 1)."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import connection

from apps.bridge.models import Batch, StagedRecord
from apps.bridge.tests.api import letter, send
from apps.bridge.tests.builders import computer
from core.events.models import Event

ATTEMPTS = 4


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize(("version", "status", "records"), [(1, 201, 1), (2, 400, 0)])
def test_same_batch_at_the_same_moment_is_saved_once(
    version: int, status: int, records: int
) -> None:
    computer()
    body = letter(format_version=version)
    start = Barrier(ATTEMPTS, timeout=5)

    def attempt(_number: int) -> int:
        try:
            start.wait()
            return int(send(body).status_code)
        finally:
            connection.close()

    with ThreadPoolExecutor(ATTEMPTS) as pool:
        answers = list(pool.map(attempt, range(ATTEMPTS)))

    assert answers == [status] * ATTEMPTS
    assert (Batch.objects.count(), StagedRecord.objects.count()) == (1, records)
    assert Event.objects.count() == 1
