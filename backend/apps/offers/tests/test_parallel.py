"""Two people press the button at the same moment (KA 3 of step 1.14)."""

import pytest

from apps.cases.application.queries import case_card
from apps.offers.application.commands import (
    accept_offer,
    approve_and_send,
    create_offer,
    edit_offer,
    reject_offer,
    send_unapproved,
    set_deputy,
    withdraw_approval,
)
from apps.offers.application.errors import OfferChangedError
from apps.offers.domain.approval import WithoutReason
from apps.offers.domain.states import OfferKind
from apps.offers.models import Approval, ApprovalDelegate, Offer, OfferLine, UnapprovedSend
from apps.offers.tests.builders import offer, saying, sent, typed, waiting
from core.auth.tests.builders import staff
from core.events.models import Event
from core.permissions.roles import Role
from tests.company import as_, boss, seller
from tests.goods import TODAY
from tests.parallel import at_the_same_moment
from tests.work import new_case, why_won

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


def test_customer_does_not_take_and_refuse_one_offer_at_once() -> None:
    user, known, reason_id = boss(), sent(), why_won()

    results = at_the_same_moment(
        lambda: accept_offer(as_(user), offer_id=known.pk, version=3, reason_id=reason_id),
        lambda: reject_offer(as_(user), offer_id=known.pk, version=3, why="Za drogo"),
    )

    assert [isinstance(one, OfferChangedError) for one in results].count(True) == 1
    known.refresh_from_db()
    is_taken = results[0] is None
    assert known.state == ("ACCEPTED" if is_taken else "REJECTED")
    assert known.rejected_because == ("" if is_taken else "Za drogo")
    assert case_card(user, known.case_id).row.state == ("WON" if is_taken else "OPEN")
    kinds = Event.objects.filter(type__in=["offer.accepted", "offer.rejected"])
    assert kinds.count() == 1


def test_owner_decides_and_the_team_takes_back_at_once_and_one_wins() -> None:
    owner, known = boss(), waiting()

    results = at_the_same_moment(
        lambda: approve_and_send(as_(owner), offer_id=known.pk, version=3),
        lambda: withdraw_approval(as_(owner), offer_id=known.pk, version=3),
    )

    assert [isinstance(one, OfferChangedError) for one in results].count(True) == 1
    known.refresh_from_db()
    is_out = results[0] is None
    assert known.state == ("SENT" if is_out else "DRAFT")
    assert Event.objects.filter(type="offer.version.sent").count() == is_out


def test_owner_decides_and_somebody_sends_without_them_at_once_and_it_goes_out_once() -> None:
    """KA 7 of step 1.15."""
    owner, other, known = boss(), staff("drugi@example.test", role=Role.OWNER), waiting()

    results = at_the_same_moment(
        lambda: approve_and_send(as_(owner), offer_id=known.pk, version=3),
        lambda: send_unapproved(
            as_(other), offer_id=known.pk, version=3, reason=WithoutReason.CUSTOMER_WAITS
        ),
    )

    assert [isinstance(one, OfferChangedError) for one in results].count(True) == 1
    assert Event.objects.filter(type="offer.version.sent").count() == 1
    is_without = results[1] is None
    assert UnapprovedSend.objects.count() == is_without
    assert Approval.objects.get().decision == ("BYPASSED" if is_without else "APPROVED")


def test_owner_who_names_two_deputies_at_once_has_one() -> None:
    owner, people = boss(), [seller(), seller(email="piotr@example.test")]

    results = at_the_same_moment(
        *[
            lambda person=person: set_deputy(as_(owner), person_id=person.pk, last_day=TODAY)
            for person in people
        ]
    )

    assert ApprovalDelegate.objects.count() == len(set(results)) == 2
    assert ApprovalDelegate.objects.filter(ended_at=None).count() == 1
