"""Many uploads at once count one after another (docs/05 §9)."""

from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from threading import Barrier

import pytest
from django.db import connections

from core.actions.application.context import Context
from core.auth.tests.builders import CLOCK, staff
from core.domain.ids import ObjectRef
from core.files.application import commands
from core.files.application.adding import add_file
from core.files.application.commands import TooManyFilesError
from core.files.models import StoredFile
from core.files.tests import samples
from core.files.tests.builders import OWNER_KIND, customer_of, register_file_owner

pytestmark = pytest.mark.django_db(transaction=True)
AT_ONCE = 4


def test_limit_cannot_be_passed_by_asking_many_times_at_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    register_file_owner(monkeypatch)
    monkeypatch.setattr(commands, "MOST_IN_AN_HOUR", 1)
    anna = staff()
    record = ObjectRef(OWNER_KIND, customer_of(anna).pk)
    start = Barrier(AT_ONCE)

    def add(number: int) -> bool:
        try:
            ctx = Context.for_person(anna, clock=CLOCK, idempotency_key=f"k{number}")
            start.wait(3)
            add_file(ctx, owner=record, name="a.pdf", content=BytesIO(samples.PDF))
        except TooManyFilesError:
            return False
        finally:
            connections.close_all()
        return True

    with ThreadPoolExecutor(AT_ONCE) as pool:
        added = list(pool.map(add, range(AT_ONCE)))

    assert added.count(True) == 1
    assert StoredFile.objects.count() == 1
