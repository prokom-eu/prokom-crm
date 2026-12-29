"""The program repeats a batch while the first attempt is still being saved (KA 1)."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import connection

from apps.bridge.models import Batch, StagedRecord
from apps.bridge.tests.api import letter, send
from apps.bridge.tests.builders import TOKEN, computer
from core.events.models import Event

ATTEMPTS = 4


def at_the_same_moment(body: object, *, token: str) -> list[int]:
    start = Barrier(ATTEMPTS, timeout=5)

    def attempt(_number: int) -> int:
        try:
            # why: opened before the start, or the attempts would come one after another.
            connection.ensure_connection()
            start.wait()
            return int(send(body, token=token).status_code)
        finally:
            connection.close()

    with ThreadPoolExecutor(ATTEMPTS) as pool:
        return list(pool.map(attempt, range(ATTEMPTS)))


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize(("version", "status", "records"), [(1, 201, 1), (2, 400, 0)])
def test_same_batch_at_the_same_moment_is_saved_once(
    version: int, status: int, records: int
) -> None:
    computer()

    answers = at_the_same_moment(letter(format_version=version), token=TOKEN)

    assert answers == [status] * ATTEMPTS
    assert (Batch.objects.count(), StagedRecord.objects.count()) == (1, records)
    assert Event.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_flood_of_wrong_tokens_at_the_same_moment_leaves_one_trace() -> None:
    answers = at_the_same_moment(letter(), token="wrong-token-that-nobody-has-ever-issued")

    assert answers == [401] * ATTEMPTS
    assert Event.objects.count() == 1
