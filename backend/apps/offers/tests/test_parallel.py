"""Two people press the button at the same moment (KA 3 of step 1.14)."""

import pytest

from apps.offers.application.commands import create_offer, edit_offer
from apps.offers.application.errors import OfferChangedError
from apps.offers.domain.states import OfferKind
from apps.offers.models import Offer, OfferLine
from apps.offers.tests.builders import offer, saying, typed
from tests.company import as_, boss
from tests.parallel import at_the_same_moment
from tests.work import new_case

pytestmark = pytest.mark.django_db(transaction=True)


def test_offers_of_one_line_saved_at_once_get_different_numbers() -> None:
    user, case = boss(), new_case()

    at_the_same_moment(*[lambda: create_offer(as_(user), case_id=case.pk, kind=OfferKind.FULL)] * 4)

    numbers = Offer.objects.order_by("number").values_list("number", flat=True)
    assert [*numbers] == [f"BIZ/2027/01/00{last}" for last in range(1, 5)]


def test_of_two_people_who_save_one_draft_at_once_one_learns_that_it_changed() -> None:
    user, known = boss(), offer()
    contents = [saying(typed(name)) for name in ("Kamera", "Rejestrator")]

    results = at_the_same_moment(
        *[
            lambda content=content: edit_offer(
                as_(user), offer_id=known.pk, version=1, content=content
            )
            for content in contents
        ]
    )

    lost = [place for place, one in enumerate(results) if isinstance(one, OfferChangedError)]
    assert len(lost) == 1
    known.refresh_from_db()
    assert known.version == 2
    assert OfferLine.objects.get().name == ("Rejestrator", "Kamera")[lost[0]]
