"""Drafts as the panel sees them (step 1.7)."""

from collections.abc import Iterator
from dataclasses import replace
from datetime import timedelta
from io import BytesIO

import pytest
import time_machine
from pytest_django import DjangoAssertNumQueries

from apps.capture.application.commands import hand_over, reject_draft
from apps.capture.application.dto import DraftData
from apps.capture.application.queries import MOST, drafts_to_finish
from apps.capture.models import Draft
from apps.capture.tests.builders import CAMERAS, draft_of
from apps.tasks.application.queries import my_work
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from core.auth.tests.panel import Panel as AnyPanel
from core.domain.ids import ObjectRef
from core.files.application.adding import add_file
from tests.company import ANNA, as_, boss, customer, seller
from tests.work import all_cases, start_data

pytestmark = pytest.mark.django_db
OLA = "ola@example.test"
QUESTIONS = 6


class Panel(AnyPanel):
    def __init__(self, user: StaffUser) -> None:
        super().__init__(user, "/api/v1/drafts")


@pytest.fixture(autouse=True)
def _on_that_day() -> Iterator[None]:
    with time_machine.travel(NOW, tick=False):
        yield


def test_draft_comes_back_with_what_was_recognised_and_what_is_missing() -> None:
    anna, hotel = seller(), customer(person=ANNA)
    panel = Panel(anna)

    written = {"text": "Chce kamery", "phone": "600 000 000", "author_id": str(anna.pk)}
    saved = panel.ask("post", "", written)
    [draft] = panel.read("").json()["drafts"]

    assert saved.status_code == 201
    assert draft == {
        "id": saved.json()["id"],
        "version": 1,
        "state": "OPEN",
        "text": "Chce kamery",
        "phone": "600 000 000",
        "waits_today": False,
        "captured_at": "2027-01-14T10:00:00+01:00",
        "author_id": str(anna.pk),
        "author_name": anna.full_name,
        "holder_id": str(anna.pk),
        "holder_name": anna.full_name,
        "reason": "",
        "result": None,
        "files": [],
        "missing": [],
        "nips": [],
        "phones": ["+48600000000"],
        "customers": [{"id": str(hotel.pk), "name": hotel.name}],
    }


@pytest.mark.parametrize(
    ("phone", "phones"), [("600 000 00", []), ("600 000 000", ["+48600000000"])]
)
def test_number_of_things_is_not_a_part_of_the_phone(phone: str, phones: list[str]) -> None:
    anna = seller()

    draft = draft_of(anna, DraftData(phone=phone, text="3 kamery"))

    assert Panel(anna).read(f"/{draft.pk}").json()["phones"] == phones


def test_sending_the_same_draft_again_gives_the_same_answer() -> None:
    anna = seller()
    panel = Panel(anna)
    captured = {
        "phone": "600 000 000",
        "captured_at": "2027-01-14T08:00:00+01:00",
        "author_id": str(anna.pk),
    }

    answers = [panel.ask("post", "", captured, key="z-telefonu-1") for _ in range(2)]

    assert [one.status_code for one in answers] == [201, 201]
    assert answers[0].json() == answers[1].json()
    assert Draft.objects.count() == 1


def test_list_starts_with_a_waiting_customer_and_then_goes_from_the_oldest() -> None:
    anna = seller()
    for text, days, waits in (("nowy", 0, False), ("stary", 2, False), ("czeka", 0, True)):
        captured = NOW - timedelta(days=days)
        draft_of(anna, DraftData(text=text, captured_at=captured, waits_today=waits))

    listed = Panel(anna).read("").json()["drafts"]

    assert [one["text"] for one in listed] == ["czeka", "stary", "nowy"]


def test_list_holds_only_what_this_person_has_to_finish() -> None:
    anna, ola = seller(), seller(email=OLA)
    given, rejected = draft_of(anna), draft_of(anna, DraftData(text="Pomyłka"))
    hand_over(as_(anna), draft_id=given.pk, holder_id=ola.pk)
    reject_draft(as_(anna), draft_id=rejected.pk, version=1, reason="Pomyłka")

    assert Panel(anna).read("").json()["drafts"] == []
    assert [one["id"] for one in Panel(ola).read("").json()["drafts"]] == [str(given.pk)]


def test_author_still_sees_a_draft_given_to_somebody_and_a_rejected_one() -> None:
    anna, ola = seller(), seller(email=OLA)
    draft = draft_of(anna)
    hand_over(as_(anna), draft_id=draft.pk, holder_id=ola.pk)
    reject_draft(as_(ola), draft_id=draft.pk, version=2, reason="Klient zrezygnował")

    card = Panel(anna).read(f"/{draft.pk}").json()

    assert (card["state"], card["reason"]) == ("REJECTED", "Klient zrezygnował")
    assert card["holder_name"] == ola.full_name


def test_whole_way_of_a_draft_through_the_panel() -> None:
    anna, ola = seller(), seller(email=OLA)
    draft, panel = draft_of(anna), Panel(anna)
    whole = {"text": "Dwie kamery", "phone": "", "waits_today": True}

    answers = [
        panel.ask("put", f"/{draft.pk}", {"version": 1, "draft": whole}),
        panel.ask("put", f"/{draft.pk}/holder", {"holder_id": str(ola.pk)}),
        panel.ask("post", f"/{draft.pk}/reject", {"version": 3, "reason": "Pomyłka"}),
        panel.ask("post", f"/{draft.pk}/reject", {"version": 3, "reason": "Pomyłka"}),
    ]

    assert [one.status_code for one in answers] == [204, 204, 204, 409]
    assert answers[-1].json()["code"] == "draft_closed"


@pytest.mark.parametrize(
    "body",
    [
        {"text": "x" * 5001},
        {"phone": "6" * 51},
        {"captured_at": "2027-01-14T08:00:00"},
        {"holder_id": "00000000-0000-0000-0000-000000000000"},
    ],
)
def test_wrong_or_unknown_field_is_refused(body: dict[str, object]) -> None:
    anna = seller()

    answer = Panel(anna).ask("post", "", {"author_id": str(anna.pk)} | body)

    assert answer.status_code == 400
    assert [*answer.json()["errors"]] == [*body]


def test_photo_belongs_to_the_draft() -> None:
    anna = seller()
    draft = draft_of(anna)
    photo = BytesIO(b"\xff\xd8\xff" + b"0" * 20)

    added = add_file(as_(anna), owner=ObjectRef("draft", draft.pk), name="szafa.jpg", content=photo)

    [file] = Panel(anna).read(f"/{draft.pk}").json()["files"]
    assert file == {"id": str(added), "name": "szafa.jpg", "media_type": "image/jpeg"}


def test_people_who_can_finish_a_draft() -> None:
    anna = seller()

    [holder] = Panel(anna).read("/holders").json()["holders"]

    assert holder == {"id": str(anna.pk), "name": anna.full_name, "lines": ["BIZNES"]}


def test_longer_list_asks_the_database_no_more_often(
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    anna = seller()
    customer(person=ANNA)
    for number in range(5):
        draft_of(anna, replace(CAMERAS, text=f"{CAMERAS.text} {number}x"))

    with django_assert_num_queries(QUESTIONS):
        assert len(drafts_to_finish(anna).drafts) == 5


def test_screen_knows_that_there_are_more() -> None:
    anna = seller()
    Draft.objects.bulk_create(
        Draft(author=anna, holder=anna, captured_at=NOW, saved_at=NOW) for _ in range(MOST + 1)
    )

    page = drafts_to_finish(anna)

    assert (len(page.drafts), page.has_more) == (MOST, True)


def test_owners_see_drafts_that_nobody_finished_for_three_days() -> None:
    anna = seller()
    for text, age in (("dwa dni", 2), ("trzy dni", 3), ("cztery dni", 4), ("odrzucony", 5)):
        captured = NOW - timedelta(days=age)
        draft_of(anna, DraftData(text=text, captured_at=captured))
    rejected = Draft.objects.get(text="odrzucony")
    reject_draft(as_(anna), draft_id=rejected.pk, version=1, reason="Pomyłka")

    forgotten = Panel(boss()).read("/forgotten").json()["drafts"]

    assert [(one["text"], one["holder_name"]) for one in forgotten] == [
        ("cztery dni", anna.full_name)
    ]


def test_forgotten_drafts_are_only_for_owners() -> None:
    assert Panel(seller()).read("/forgotten").status_code == 403


@pytest.mark.parametrize(
    ("into", "kind"),
    [
        (
            {
                "customer": {
                    "kind": "COMPANY",
                    "name": "Willa Zmyślona",
                    "lines": ["BIZNES"],
                    "phone": "600 000 000",
                }
            },
            "customer",
        ),
        (
            {
                "case": {
                    "line": "BIZNES",
                    "kind": "SALE",
                    "title": "Kamery",
                    "new_customer": {"kind": "PERSON", "name": "Jan Zmyślony", "lines": ["BIZNES"]},
                }
            },
            "case",
        ),
    ],
)
def test_draft_is_finished_through_the_panel(into: dict[str, object], kind: str) -> None:
    start_data()
    anna = seller()
    draft, panel = draft_of(anna), Panel(anna)

    made = panel.ask("post", f"/{draft.pk}/finish", {"version": 1, **into})

    assert made.status_code == 201, made.content
    card = panel.read(f"/{draft.pk}").json()
    assert (card["state"], card["result"]) == ("FINISHED", {"kind": kind, "id": made.json()["id"]})
    assert panel.read("").json()["drafts"] == []


def test_case_from_a_draft_may_be_taken_at_once() -> None:
    start_data()
    anna = seller()
    step = {"text": "Oddzwoń", "at": "2027-01-15T10:00:00+01:00"}
    case = {"line": "BIZNES", "kind": "SALE", "title": "Kamery", "owner_id": str(anna.pk)}

    made = Panel(anna).ask(
        "post",
        f"/{draft_of(anna).pk}/finish",
        {"version": 1, "case": {**case, "next_step": step}},
    )

    assert made.status_code == 201, made.content
    [(_, _, leader)] = all_cases()
    assert leader == anna.pk


def test_draft_is_finished_as_a_task_about_a_customer() -> None:
    anna, hotel = seller(), customer(person=ANNA)
    draft, panel = draft_of(anna), Panel(anna)
    task = {
        "title": "Oddzwoń",
        "assignee_id": str(anna.pk),
        "due_at": "2027-01-15T10:00:00+01:00",
        "customer_id": str(hotel.pk),
    }

    made = panel.ask("post", f"/{draft.pk}/finish", {"version": 1, "task": task})

    assert made.status_code == 201, made.content
    [added] = my_work(anna, now=NOW).tasks
    assert added.customer
    assert (str(added.id), added.customer.id) == (made.json()["id"], hotel.pk)


@pytest.mark.parametrize("into", [{}, {"customer": {}, "task": {}}])
def test_draft_becomes_exactly_one_thing(into: dict[str, object]) -> None:
    anna = seller()

    answer = Panel(anna).ask("post", f"/{draft_of(anna).pk}/finish", {"version": 1, **into})

    assert answer.status_code == 400


def test_person_sets_the_hour_of_reminders() -> None:
    panel = Panel(seller())

    before = panel.read("/reminder-hour").json()
    changed = panel.ask("put", "/reminder-hour", {"at": "12:30"})
    wrong = panel.ask("put", "/reminder-hour", {"at": "25:00"})

    assert before == {"at": "16:00"}
    assert (changed.status_code, wrong.status_code) == (204, 400)
    assert panel.read("/reminder-hour").json() == {"at": "12:30"}
