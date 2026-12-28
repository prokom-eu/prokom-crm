"""KA4 and KA6 of step 0.5: a file is as closed as the record it belongs to (docs/21 §2)."""

from collections.abc import Iterator
from typing import Any
from uuid import UUID

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings

from core.auth.models import StaffUser
from core.auth.tests.browser import Browser, logged_in
from core.auth.tests.builders import NOW, staff
from core.dataclass.ai import fields_for_ai
from core.dataclass.classes import DataClass
from core.domain.ids import new_id
from core.files.api import upload_limit
from core.files.models import StoredFile
from core.files.permissions import FILES_USE
from core.files.registry import file_owners
from core.files.tests import samples
from core.files.tests.builders import OWNER_KIND, customer_of, register_file_owner
from core.modules.tests.builders import turn
from core.permissions.roles import Role
from tests.fakes import MemoryStorage

pytestmark = pytest.mark.django_db
FILES = "/api/v1/files"


@pytest.fixture(autouse=True)
def example_owner(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    register_file_owner(monkeypatch)
    monkeypatch.setattr(MemoryStorage, "shared", {})
    yield


def upload(  # noqa: PLR0913 why: every part of one request
    browser: Browser,
    owner_id: UUID,
    *,
    name: str = "umowa.pdf",
    content: bytes = samples.PDF,
    declared: str = "application/pdf",
    kind: str = OWNER_KIND,
    **extra: str,
) -> Any:
    data = {
        "file": SimpleUploadedFile(name, content, content_type=declared),
        "owner_kind": kind,
        "owner_id": str(owner_id),
        **extra,
    }
    headers = {
        "X-CSRFToken": browser.cookies["csrftoken"].value,
        "Origin": browser.origin,
        "Idempotency-Key": str(new_id()),
    }
    return browser.post(FILES, data, format="multipart", headers=headers)


@pytest.fixture
def anna() -> StaffUser:
    return staff()


@pytest.fixture
def file_of_anna(anna: StaffUser) -> tuple[Browser, str]:
    browser = logged_in(anna)[0]
    answer = upload(browser, customer_of(anna).pk)
    assert answer.status_code == 201, answer.content
    return browser, f"{FILES}/{answer.json()['id']}"


def test_downloaded_file_cannot_run_on_our_page(file_of_anna: tuple[Browser, str]) -> None:
    browser, address = file_of_anna

    answer = browser.get(address)

    assert b"".join(answer.streaming_content) == samples.PDF  # type: ignore[attr-defined]  # why: a streaming response
    assert answer.headers["Content-Type"] == "application/pdf"
    assert answer.headers["Content-Disposition"] == 'attachment; filename="umowa.pdf"'
    assert answer.headers["X-Content-Type-Options"] == "nosniff"
    assert "default-src 'none'" in answer.headers["Content-Security-Policy"]
    assert "sandbox" in answer.headers["Content-Security-Policy"]
    assert answer.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize(
    ("name", "content", "declared"),
    [
        ("zdjecie.jpg", samples.HTML, "image/jpeg"),
        ("zdjecie.png", samples.SVG, "image/png"),
        ("logo.svg", samples.SVG, "image/svg+xml"),
        ("strona.html", samples.JPEG, "image/jpeg"),
        ("umowa.pdf", samples.EXE, "application/pdf"),
    ],
)
def test_page_that_pretends_to_be_a_photo_is_refused(
    anna: StaffUser, name: str, content: bytes, declared: str
) -> None:
    browser = logged_in(anna)[0]

    answer = upload(browser, customer_of(anna).pk, name=name, content=content, declared=declared)

    assert (answer.status_code, answer.json()["code"]) == (400, "file_type_not_allowed")
    assert not StoredFile.objects.exists()
    assert MemoryStorage.shared == {}


def test_type_declared_by_the_browser_means_nothing(anna: StaffUser) -> None:
    browser = logged_in(anna)[0]

    answer = upload(browser, customer_of(anna).pk, declared="text/html")

    assert browser.get(f"{FILES}/{answer.json()['id']}").headers["Content-Type"] == (
        "application/pdf"
    )


def test_foreign_file_and_missing_one_look_the_same(file_of_anna: tuple[Browser, str]) -> None:
    piotr = logged_in(staff("piotr@example.test"))[0]

    foreign, missing = piotr.get(file_of_anna[1]), piotr.get(f"{FILES}/{new_id()}")

    assert (foreign.status_code, missing.status_code) == (403, 403)
    assert foreign.content == missing.content


def test_right_to_the_record_lost_later_closes_the_file(
    anna: StaffUser, file_of_anna: tuple[Browser, str]
) -> None:
    browser, address = file_of_anna
    assert browser.get(address).status_code == 200

    StaffUser.objects.filter(pk=anna.pk).update(role=Role.SHOP)

    assert browser.get(address).status_code == 403


def test_file_of_a_module_that_is_off_is_closed(file_of_anna: tuple[Browser, str]) -> None:
    browser, address = file_of_anna

    turn("customers", on=False)

    assert browser.get(address).status_code == 403


def test_file_whose_owner_nobody_knows_is_closed_also_for_the_owner_of_the_company(
    file_of_anna: tuple[Browser, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    boss = logged_in(staff("szef@example.test", role=Role.OWNER))[0]
    assert boss.get(file_of_anna[1]).status_code == 200

    monkeypatch.setattr(file_owners, "_owners", {})

    assert boss.get(file_of_anna[1]).status_code == 403


def test_nobody_adds_a_file_to_a_foreign_or_unknown_record(anna: StaffUser) -> None:
    foreign = customer_of(staff("piotr@example.test"))
    browser = logged_in(anna)[0]

    answers = [
        upload(browser, foreign.pk),
        upload(browser, new_id()),
        upload(browser, customer_of(anna).pk, kind="invoice"),
    ]

    assert [answer.status_code for answer in answers] == [403, 403, 403]
    assert MemoryStorage.shared == {}


def test_right_to_look_does_not_let_anybody_add(monkeypatch: pytest.MonkeyPatch) -> None:
    register_file_owner(monkeypatch, view=FILES_USE)
    seller = staff("sklep@example.test", role=Role.SHOP)
    browser, record = logged_in(seller)[0], customer_of(seller)
    file = StoredFile.objects.create(
        owner_kind=OWNER_KIND,
        owner_id=record.pk,
        name="umowa.pdf",
        media_type="application/pdf",
        size=1,
        sha256="ab" * 32,
        data_class=DataClass.CONFIDENTIAL,
        added_by=seller,
        added_at=NOW,
    )
    MemoryStorage.shared["ab" * 32] = b"x"

    assert browser.get(f"{FILES}/{file.pk}").status_code == 200
    assert upload(browser, record.pk).json()["code"] == "record_denied"
    assert StoredFile.objects.count() == 1


def test_too_large_body_is_refused_before_anybody_reads_it(
    anna: StaffUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The check of CSRF reads the whole form, and it runs before logging in."""
    monkeypatch.setattr(upload_limit, "LARGEST_BODY", 100)
    record = customer_of(anna)

    for browser in (Browser(), logged_in(anna)[0]):
        answer = upload(browser, record.pk, content=samples.PDF * 10)
        assert (answer.status_code, answer.json()["code"]) == (413, "too_large")


def test_upload_needs_the_token_a_key_and_nothing_more(anna: StaffUser) -> None:
    browser, record = logged_in(anna)[0], customer_of(anna)
    data = {"file": SimpleUploadedFile("a.pdf", samples.PDF), "owner_kind": OWNER_KIND}

    without_token = browser.post(FILES, data, format="multipart")
    without_key = browser.post(
        FILES,
        data | {"file": SimpleUploadedFile("a.pdf", samples.PDF), "owner_id": str(record.pk)},
        format="multipart",
        headers={"X-CSRFToken": browser.cookies["csrftoken"].value, "Origin": browser.origin},
    )

    assert (without_token.status_code, without_token.json()["code"]) == (403, "csrf_failed")
    assert (without_key.status_code, without_key.json()["code"]) == (
        400,
        "idempotency_key_missing",
    )
    assert upload(browser, record.pk, data_class="public").status_code == 400


def test_file_waits_for_a_class_that_ai_may_get(file_of_anna: tuple[Browser, str]) -> None:
    assert file_of_anna
    file = StoredFile.objects.get()

    assert fields_for_ai(file, allowed={DataClass.PUBLIC, DataClass.INTERNAL}) == {}


@pytest.mark.parametrize("inside", ["files", "backend/files", ""])
def test_folder_of_files_inside_the_code_stops_the_deployment(inside: str) -> None:
    from django.conf import settings  # noqa: PLC0415 why: read inside the override

    from core.files.checks import files_are_outside_the_code  # noqa: PLC0415 why: as above

    code = settings.BASE_DIR.parent
    with override_settings(FILES_ROOT=str(code / inside)):
        assert [error.id for error in files_are_outside_the_code()] == ["core_files.E001"]
    with override_settings(FILES_ROOT=str(code.parent / "somewhere-else")):
        assert files_are_outside_the_code() == []
