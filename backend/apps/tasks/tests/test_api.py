"""Tasks, promises and comments as the panel sees them (step 1.5)."""

from collections.abc import Iterator
from typing import Any

import pytest
import time_machine
from pytest_django import DjangoAssertNumQueries

from apps.tasks.application.commands import finish_task
from apps.tasks.application.queries import case_comments, case_work, my_work
from apps.tasks.models import Promise, Task
from apps.tasks.tests.builders import TOMORROW, comment_by, promise_of, task_for
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from core.auth.tests.panel import Panel as AnyPanel
from tests.company import ANNA, as_, customer, seller
from tests.work import led_by

pytestmark = pytest.mark.django_db
WHEN = TOMORROW.isoformat()
WORK_QUESTIONS, COMMENT_QUESTIONS = 15, 4


class Panel(AnyPanel):
    def __init__(self, user: StaffUser) -> None:
        super().__init__(user, "/api/v1")


@pytest.fixture(autouse=True)
def _on_that_day() -> Iterator[None]:
    with time_machine.travel(NOW, tick=False):
        yield


def statuses(*answers: Any) -> list[int]:
    return [one.status_code for one in answers]


def test_card_of_a_case_shows_its_work() -> None:
    anna, hotel = seller(), customer(person=ANNA)
    case = led_by(anna, customer_id=hotel.pk)
    panel, about = Panel(anna), {"case_id": str(case.pk)}
    task = {"title": "Zadzwoń", "assignee_id": str(anna.pk), "due_at": WHEN}
    word = {
        "text": "Oddzwonię",
        "promised_by": str(anna.pk),
        "due_at": WHEN,
        "contact_id": str(hotel.contacts.get().pk),
    }
    added = [
        panel.ask("post", "/tasks", {"task": task, "about": about}),
        panel.ask("post", "/promises", {"promise": word, "about": about}),
        panel.ask("post", f"/tasks/cases/{case.pk}/comments", {"text": "Klient woli środę"}),
    ]
    assert statuses(*added) == [201] * 3, [one.content for one in added]
    task_id, promise_id, comment_id = (one.json()["id"] for one in added)

    work = panel.read(f"/tasks/cases/{case.pk}").json()
    comments = panel.read(f"/tasks/cases/{case.pk}/comments").json()

    of_case = {"id": str(case.pk), "number": case.number, "title": case.title}
    about_whom = {"id": str(hotel.pk), "name": hotel.name}
    assert work["tasks"] == [
        {
            "id": task_id,
            "version": 1,
            "title": "Zadzwoń",
            "assignee_id": str(anna.pk),
            "assignee_name": anna.full_name,
            "due_at": "2027-01-15T10:00:00+01:00",
            "done_at": None,
            "origin": "PERSON",
            "case": of_case,
            "customer": about_whom,
            "has_hidden_customer": False,
        }
    ]
    assert work["promises"] == [
        {
            "id": promise_id,
            "text": "Oddzwonię",
            "promised_by": str(anna.pk),
            "promised_by_name": anna.full_name,
            "due_at": "2027-01-15T10:00:00+01:00",
            "kept_at": None,
            "contact_id": str(hotel.contacts.get().pk),
            "case": of_case,
            "customer": about_whom,
            "has_hidden_customer": False,
        }
    ]
    assert not work["has_more"]
    assert not comments["has_more"]
    assert comments["comments"] == [
        {
            "id": comment_id,
            "author_id": str(anna.pk),
            "author_name": anna.full_name,
            "text": "Klient woli środę",
            "created_at": "2027-01-14T10:00:00+01:00",
        }
    ]


def test_my_list_has_what_is_to_do_and_what_is_late() -> None:
    anna = seller()
    case = led_by(anna)
    task, promise = task_for(anna, case.pk), promise_of(anna, case.pk)
    panel = Panel(anna)
    changed = {"title": "Wyślij", "assignee_id": str(anna.pk), "due_at": WHEN}

    assert panel.read("/tasks/mine").json()["broken_promises"] == []
    answers = [
        panel.ask("put", f"/tasks/{task.pk}", {"version": 1, "task": changed}),
        panel.ask("post", f"/tasks/{task.pk}/done"),
    ]
    assert statuses(*answers) == [204, 204]
    Promise.objects.filter(pk=promise.pk).update(due_at=NOW)
    mine = panel.read("/tasks/mine").json()
    kept = panel.ask("post", f"/promises/{promise.pk}/kept")

    assert mine["tasks"] == []
    assert [one["id"] for one in mine["broken_promises"]] == [str(promise.pk)]
    assert kept.status_code == 204


@pytest.mark.parametrize(
    "about", [{}, {"case_id": "x"}, {"case_id": str(TOMORROW), "invoice_id": "y"}]
)
def test_promise_names_one_thing_it_is_about(about: dict[str, str]) -> None:
    anna = seller()
    word = {"text": "Oddzwonię", "promised_by": str(anna.pk), "due_at": WHEN}

    refused = Panel(anna).ask("post", "/promises", {"promise": word, "about": about})

    assert refused.status_code == 400


def test_customer_attached_to_the_case_later_shows_at_its_old_tasks() -> None:
    anna, hotel = seller(), customer()
    task = task_for(anna, led_by(anna, customer_id=hotel.pk).pk)
    # As if the case had had nobody when the task was added.
    Task.objects.filter(pk=task.pk).update(customer_id=None)

    [shown] = Panel(anna).read("/tasks/mine").json()["tasks"]

    assert shown["customer"] == {"id": str(hotel.pk), "name": hotel.name}


def test_both_a_case_and_a_customer_are_too_much() -> None:
    anna, hotel = seller(), customer()
    word = {"text": "Oddzwonię", "promised_by": str(anna.pk), "due_at": WHEN}
    both = {"case_id": str(led_by(anna).pk), "customer_id": str(hotel.pk)}

    refused = Panel(anna).ask("post", "/promises", {"promise": word, "about": both})

    assert refused.status_code == 400


def test_task_of_ones_own_and_about_a_customer() -> None:
    anna, hotel = seller(), customer()
    panel = Panel(anna)
    task = {"title": "Zamów kawę", "assignee_id": str(anna.pk), "due_at": WHEN}

    answers = [
        panel.ask("post", "/tasks", {"task": task}),
        panel.ask("post", "/tasks", {"task": task, "about": {"customer_id": str(hotel.pk)}}),
    ]

    assert statuses(*answers) == [201, 201]
    rows = panel.read("/tasks/mine").json()["tasks"]
    assert [row["customer"] and row["customer"]["name"] for row in rows] == [None, hotel.name]


def test_too_many_mentions_are_refused() -> None:
    anna = seller()
    case = led_by(anna)
    many = [str(comment_by(anna, case.pk).pk) for _ in range(21)]

    refused = Panel(anna).ask(
        "post", f"/tasks/cases/{case.pk}/comments", {"text": "Hej", "mentioned": many}
    )

    assert refused.status_code == 400


@pytest.mark.parametrize("rows", [1, 3])
def test_list_takes_the_same_number_of_questions(
    rows: int, django_assert_num_queries: DjangoAssertNumQueries
) -> None:
    anna = seller()
    for number in range(rows):
        case = led_by(anna, customer_id=customer(f"Firma {number}").pk)
        task_for(anna, case.pk)
        promise_of(anna, case.pk)

    with django_assert_num_queries(13):
        work = my_work(anna, now=TOMORROW)

    assert (len(work.tasks), len(work.broken_promises)) == (rows, rows)


@pytest.mark.parametrize("people", [1, 3])
def test_card_of_a_case_takes_the_same_number_of_questions(
    people: int, django_assert_num_queries: DjangoAssertNumQueries
) -> None:
    anna = seller()
    case = led_by(anna, customer_id=customer().pk).pk
    for number in range(people):
        colleague = seller(email=f"osoba{number}@example.test")
        task_for(colleague, case)
        promise_of(colleague, case)
        comment_by(colleague, case)

    with django_assert_num_queries(WORK_QUESTIONS):
        assert len(case_work(anna, case).tasks) == people
    with django_assert_num_queries(COMMENT_QUESTIONS):
        assert len(case_comments(anna, case).comments) == people


def test_older_comments_come_page_by_page(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apps.tasks.application.queries.PAGE", 2)
    anna = seller()
    case = led_by(anna).pk
    written = [comment_by(anna, case).pk for _ in range(3)]

    first = case_comments(anna, case)
    second = case_comments(anna, case, before=first.comments[-1].id)

    assert [one.id for one in (*first.comments, *second.comments)] == written[::-1]
    assert (first.has_more, second.has_more) == (True, False)


def test_limit_never_hides_an_open_task_behind_a_finished_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("apps.tasks.application.rows.MOST", 1)
    anna = seller()
    case = led_by(anna).pk
    done, still_open = task_for(anna, case), task_for(anna, case)
    finish_task(as_(anna), task_id=done.pk)

    work = case_work(anna, case)

    assert ([one.id for one in work.tasks], work.has_more) == ([still_open.pk], True)


def test_task_from_the_bar_can_be_taken_back() -> None:
    anna = seller()
    panel, task = Panel(anna), task_for(anna)

    assert panel.ask("delete", f"/tasks/{task.pk}").status_code == 204
    assert panel.read("/tasks/mine").json()["tasks"] == []
    assert panel.ask("delete", f"/tasks/{task.pk}").status_code in {403, 404}
