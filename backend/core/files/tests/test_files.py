"""Adding a file to a record and getting it back (docs/05 §9)."""

from io import BytesIO
from uuid import UUID

import pytest

from core.actions.application.context import Context
from core.actions.application.idempotency import KeyReusedError
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, NOW, staff
from core.dataclass.classes import DataClass
from core.domain.ids import ObjectRef, new_id
from core.events.models import Event
from core.files.application import adding
from core.files.application.adding import (
    FileTooLargeError,
    InvalidFileNameError,
    TooManyFilesError,
    add_file,
)
from core.files.application.reading import open_file
from core.files.models import StoredFile
from core.files.tests import samples
from core.files.tests.builders import OWNER_KIND, customer_of, register_file_owner

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def example_owner(monkeypatch: pytest.MonkeyPatch) -> None:
    register_file_owner(monkeypatch)


@pytest.fixture
def anna() -> StaffUser:
    return staff()


@pytest.fixture
def customer(anna: StaffUser) -> ObjectRef:
    return ObjectRef(OWNER_KIND, customer_of(anna).pk)


def add(
    user: StaffUser,
    owner: ObjectRef,
    *,
    name: str = "umowa.pdf",
    content: bytes = samples.PDF,
    key: str = "",
) -> UUID:
    ctx = Context.for_person(user, clock=CLOCK, idempotency_key=key or str(new_id()))
    return add_file(ctx, owner=owner, name=name, content=BytesIO(content))


def test_file_comes_back_with_its_name_and_type(anna: StaffUser, customer: ObjectRef) -> None:
    file_id = add(anna, customer, name="Umowa Łódź.pdf")

    file, content = open_file(anna, file_id)

    assert content.read() == samples.PDF
    assert (file.name, file.media_type, file.size) == (
        "Umowa Łódź.pdf",
        "application/pdf",
        len(samples.PDF),
    )
    assert (file.added_by, file.added_at) == (anna, NOW)
    assert file.data_class == DataClass.CONFIDENTIAL


def test_second_click_adds_one_file(anna: StaffUser, customer: ObjectRef) -> None:
    first = add(anna, customer, key="click")

    assert add(anna, customer, key="click") == first
    with pytest.raises(KeyReusedError):
        add(anna, customer, key="click", content=samples.PDF + b"other")
    assert StoredFile.objects.count() == 1


def test_the_same_content_twice_is_two_files(anna: StaffUser, customer: ObjectRef) -> None:
    add(anna, customer, name="a.pdf")
    add(anna, customer, name="b.pdf")

    assert StoredFile.objects.count() == 2


def test_log_says_what_was_added_without_the_name(anna: StaffUser, customer: ObjectRef) -> None:
    file_id = add(anna, customer, name="Jan Testowy.pdf")

    event = Event.objects.get()
    assert (event.type, event.subject_id) == ("file.added", file_id)
    assert event.payload == {
        "data": {
            "owner_kind": "customer",
            "owner_id": str(customer.id),
            "media_type": "application/pdf",
            "size": len(samples.PDF),
        }
    }


def test_size_is_limited(
    anna: StaffUser, customer: ObjectRef, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(adding, "LARGEST_FILE", len(samples.PDF))
    add(anna, customer)

    with pytest.raises(FileTooLargeError):
        add(anna, customer, content=samples.PDF + b"x")

    assert StoredFile.objects.count() == 1


def test_number_of_files_in_an_hour_is_limited(
    anna: StaffUser, customer: ObjectRef, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(adding, "MOST_IN_AN_HOUR", 2)
    add(anna, customer)
    add(anna, customer)

    with pytest.raises(TooManyFilesError):
        add(anna, customer)

    piotr = staff("piotr@example.test")
    assert add(piotr, ObjectRef(OWNER_KIND, customer_of(piotr).pk))


@pytest.mark.parametrize(
    "name",
    [
        "",
        "a" * 197 + ".pdf",
        "a/b.pdf",
        "a\\b.pdf",
        "a\r\nSet-Cookie: x.pdf",
        "a\x00.pdf",
        # shown backwards, it would look like a file of another type
        "umowa\u202efdp.exe.pdf",
    ],
)
def test_name_that_could_cheat_is_refused(anna: StaffUser, customer: ObjectRef, name: str) -> None:
    with pytest.raises(InvalidFileNameError):
        add(anna, customer, name=name)
