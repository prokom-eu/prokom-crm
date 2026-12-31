"""Two people press the button at the same moment (KA 3 of step 1.14)."""

import pytest

from apps.offers.application.commands import create_offer
from apps.offers.domain.states import OfferKind
from apps.offers.models import Offer
from tests.company import as_, boss
from tests.parallel import at_the_same_moment
from tests.work import new_case

pytestmark = pytest.mark.django_db(transaction=True)


def test_offers_of_one_line_saved_at_once_get_different_numbers() -> None:
    user, case = boss(), new_case()

    at_the_same_moment(*[lambda: create_offer(as_(user), case_id=case.pk, kind=OfferKind.FULL)] * 4)

    numbers = Offer.objects.order_by("number").values_list("number", flat=True)
    assert [*numbers] == [f"BIZ/2027/01/00{last}" for last in range(1, 5)]
