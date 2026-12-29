"""Two people press the button at the same moment (KA 1 and 5 of step 1.4)."""

import pytest

from apps.cases.application.commands import create_case, take_case
from apps.cases.application.errors import CaseTakenError
from apps.cases.domain.progress import CaseKind
from apps.cases.models import Case
from apps.cases.tests.builders import ASKED, new_case, start_data
from core.domain.lines import BusinessLine
from tests.company import as_, boss, seller
from tests.parallel import at_the_same_moment

pytestmark = pytest.mark.django_db(transaction=True)


def test_cases_added_at_once_get_different_numbers() -> None:
    start_data()
    user = boss()

    at_the_same_moment(
        *[
            lambda: create_case(
                as_(user), line=BusinessLine.BUSINESS, kind=CaseKind.SALE, case=ASKED
            )
        ]
        * 4
    )

    numbers = Case.objects.order_by("number").values_list("number", flat=True)
    assert [*numbers] == [f"S/2027/0000{last}" for last in range(1, 5)]


def test_one_of_two_people_takes_the_case() -> None:
    first, second, case = seller(), seller(email="ola@example.test"), new_case()

    results = at_the_same_moment(
        lambda: take_case(as_(first), case_id=case.pk),
        lambda: take_case(as_(second), case_id=case.pk),
    )

    case.refresh_from_db()
    refused = [one for one in results if isinstance(one, CaseTakenError)]
    assert case.owner in {first, second}
    assert [one.details["owner"] for one in refused] == [case.owner.full_name]
