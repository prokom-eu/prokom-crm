"""What the bar finds about cases (docs/22, step 1.10, KA 1)."""

import pytest

from apps.cases.models import Case
from apps.cases.tests.builders import closed, new_case
from core.search.application.queries import search
from tests.company import boss

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("text", ["kamer", "KAMRY", "pensjonat kamery"])
def test_case_is_found_by_its_title(text: str) -> None:
    case = new_case()
    new_case(title="Rolki do kasy")

    [hit] = search(boss(), text)

    assert (hit.record.kind, hit.record.id) == ("case", case.pk)
    assert (hit.title, hit.detail) == (case.title, case.number)


def test_case_is_found_by_the_end_of_its_number() -> None:
    case = new_case()
    new_case()

    assert [hit.record.id for hit in search(boss(), case.number[-5:])] == [case.pk]
    assert [hit.record.id for hit in search(boss(), case.number.lower())] == [case.pk]


def test_open_cases_go_before_closed_ones() -> None:
    is_open = new_case()
    old = closed(boss())

    assert [hit.record.id for hit in search(boss(), "kamery")] == [is_open.pk, old.pk]
    assert Case.objects.count() == 2
