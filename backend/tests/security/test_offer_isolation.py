"""An offer of another line does not exist for this person (docs/21 §2, step 1.14)."""

import inspect
from collections.abc import Callable
from datetime import timedelta
from uuid import UUID

import pytest

from apps.offers.application import commands, queries
from apps.offers.application.dto import OfferFilters
from apps.offers.domain.approval import WithoutReason
from apps.offers.domain.mailing import WhyNotMailed
from apps.offers.domain.states import OfferKind
from apps.offers.models import Offer
from apps.offers.tests.builders import letter, offer, saying, sent, typed
from core.actions.application.context import Context
from core.actions.registry import registry
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW, staff
from core.domain.ids import new_id
from core.domain.lines import BusinessLine
from core.permissions.application.access import AccessDeniedError
from core.permissions.application.records import RecordDeniedError
from core.permissions.roles import Role
from tests.company import as_, boss, customer, seller
from tests.goods import TODAY
from tests.work import new_case, why_won

pytestmark = pytest.mark.django_db
SHOPS = BusinessLine.SHOPS

QUERIES: dict[str, Callable[[StaffUser, UUID], object]] = {
    "offer_list": lambda user, _pk: queries.offer_list(user, OfferFilters()),
    "offer_row": queries.offer_row,
    "offer_card": lambda user, pk: queries.offer_card(user, pk, day=TODAY),
    "version_card": lambda user, pk: queries.version_card(user, pk, 1, day=TODAY),
    "offer_comments": queries.offer_comments,
    "deputies": lambda user, _pk: queries.deputies(user, day=TODAY),
    "decided_by_deputies": lambda user, _pk: queries.decided_by_deputies(user),
    "sent_without_owner": lambda user, _pk: queries.sent_without_owner(user),
    "preview": lambda user, pk: queries.preview(user, pk, saying(typed()), day=TODAY),
}

OF_NO_OFFER = {"offer_list", "deputies", "decided_by_deputies", "sent_without_owner"}


def outsider() -> StaffUser:
    return seller(SHOPS, email="sklep@example.test")


def test_offer_of_another_line_cannot_be_read() -> None:
    foreign, person = offer(), outsider()

    for pk in (foreign.pk, new_id()):
        for name in QUERIES.keys() - OF_NO_OFFER:
            with pytest.raises(RecordDeniedError):
                QUERIES[name](person, pk)
    assert queries.offer_list(person, OfferFilters()).rows == ()
    assert queries.offer_list(person, OfferFilters(case_id=foreign.case_id)).rows == ()


@pytest.mark.parametrize("name", QUERIES)
def test_every_query_asks_for_the_right_itself(name: str) -> None:
    known = offer()

    with pytest.raises(AccessDeniedError):
        QUERIES[name](staff("lada@example.test", role=Role.SHOP), known.pk)


def test_every_query_is_in_the_table() -> None:
    names = {
        name
        for name, one in vars(queries).items()
        if inspect.isfunction(one) and one.__module__ == queries.__name__ and name[0] != "_"
    }

    assert names == QUERIES.keys()


def test_nobody_makes_an_offer_in_a_case_of_another_line() -> None:
    foreign, person = new_case(), outsider()

    for case_id in (foreign.pk, new_id()):
        with pytest.raises(RecordDeniedError):
            commands.create_offer(as_(person), case_id=case_id, kind=OfferKind.FULL)

    assert not Offer.objects.exists()


def test_nobody_writes_in_an_offer_of_another_line() -> None:
    foreign, person = offer(), outsider()

    for pk in (foreign.pk, new_id()):
        with pytest.raises(RecordDeniedError):
            commands.edit_offer(as_(person), offer_id=pk, version=1, content=saying(typed()))

    foreign.refresh_from_db()
    assert foreign.version == 1


CHANGES: dict[str, Callable[[Context, UUID], object]] = {
    "offers.edit_version": lambda ctx, pk: commands.edit_offer(
        ctx, offer_id=pk, version=3, content=saying(typed())
    ),
    "offers.ask_approval": lambda ctx, pk: commands.ask_approval(ctx, offer_id=pk, version=3),
    "offers.withdraw_approval": lambda ctx, pk: commands.withdraw_approval(
        ctx, offer_id=pk, version=3
    ),
    "offers.approve": lambda ctx, pk: commands.approve_offer(ctx, offer_id=pk, version=3),
    "offers.approve_and_send": lambda ctx, pk: commands.approve_and_send(
        ctx, offer_id=pk, version=3
    ),
    "offers.return": lambda ctx, pk: commands.return_offer(ctx, offer_id=pk, version=3, note="Źle"),
    "offers.send_unapproved": lambda ctx, pk: commands.send_unapproved(
        ctx, offer_id=pk, version=3, reason=WithoutReason.NO_ANSWER
    ),
    "offers.note_unapproved_seen": lambda ctx, pk: commands.note_unapproved_seen(
        ctx, offer_id=pk, number=1
    ),
    "offers.note_opening": lambda ctx, pk: commands.note_opening(ctx, offer_id=pk),
    "offers.set_answer_due": lambda ctx, pk: commands.set_answer_due(
        ctx, offer_id=pk, answer_due_at=NOW + timedelta(hours=1)
    ),
    "offers.remind_decision": lambda ctx, pk: commands.remind_decision(ctx, offer_id=pk),
    "offers.save_line": lambda ctx, pk: commands.save_line(
        ctx, offer_id=pk, line_version=1, line=typed(id=new_id())
    ),
    "offers.add_line": lambda ctx, pk: commands.add_line(
        ctx, offer_id=pk, variant_id=new_id(), line=typed()
    ),
    "offers.remove_line": lambda ctx, pk: commands.remove_line(
        ctx, offer_id=pk, line_id=new_id(), line_version=1
    ),
    "offers.take": lambda ctx, pk: commands.take_offer(ctx, offer_id=pk),
    "offers.join": lambda ctx, pk: commands.join_offer(ctx, offer_id=pk),
    "offers.hand_over": lambda ctx, pk: commands.hand_over(
        ctx, offer_id=pk, person_id=ctx.require_person().pk
    ),
    "offers.comment": lambda ctx, pk: commands.add_comment(ctx, offer_id=pk, text="Pilne"),
    "offers.remind_sending": lambda ctx, pk: commands.remind_sending(ctx, offer_id=pk),
    "offers.remind_ending": lambda ctx, pk: commands.remind_ending(ctx, offer_id=pk),
    "offers.copy": lambda ctx, pk: commands.copy_offer(
        ctx, offer_id=pk, case_id=new_case(SHOPS).pk
    ),
    "offers.mark_sent": lambda ctx, pk: commands.mark_sent(ctx, offer_id=pk, version=3),
    "offers.start_version": lambda ctx, pk: commands.start_version(ctx, offer_id=pk, version=3),
    "offers.accept": lambda ctx, pk: commands.accept_offer(
        ctx, offer_id=pk, version=3, reason_id=why_won()
    ),
    "offers.reject": lambda ctx, pk: commands.reject_offer(ctx, offer_id=pk, version=3),
    "offers.make_link": lambda ctx, pk: commands.make_link(ctx, offer_id=pk, number=1),
    "offers.send_mail": lambda ctx, pk: commands.send_mail(
        ctx, offer_id=pk, number=1, mail=letter()
    ),
    "offers.deliver_mail": lambda ctx, pk: commands.deliver_mail(
        ctx, offer_id=pk, mail_id=new_id()
    ),
    "offers.give_up_mail": lambda ctx, pk: commands.give_up_mail(
        ctx, offer_id=pk, mail_id=new_id(), why=WhyNotMailed.LATE
    ),
    "offers.keep_pdf": lambda ctx, pk: commands.keep_pdf(ctx, offer_id=pk, number=1),
    "offers.expire": lambda ctx, pk: commands.expire_offer(ctx, offer_id=pk),
}


# The owner of the company sees every line, and nobody else has these rights.
ONLY_OWNER = {"offers.send_unapproved", "offers.note_unapproved_seen"}


@pytest.mark.parametrize("name", CHANGES)
def test_nobody_changes_an_offer_of_another_line(name: str) -> None:
    foreign, person = sent(), outsider()
    # Also a deputy approves only offers of their own lines.
    commands.set_deputy(as_(boss()), person_id=person.pk, last_day=TODAY)

    for pk in (foreign.pk, new_id()):
        with pytest.raises(AccessDeniedError if name in ONLY_OWNER else RecordDeniedError):
            CHANGES[name](as_(person), pk)

    foreign.refresh_from_db()
    assert (foreign.version, foreign.state) == (3, "SENT")


def test_every_change_is_in_the_table() -> None:
    """Making a new offer has a test of its own above; a deputy belongs to no line."""
    names = {one.info.name for one in registry if one.info.name.startswith("offers.")}

    others = {"offers.create", "offers.set_deputy", "offers.end_deputy"}
    assert names - others == CHANGES.keys()


def test_offer_is_not_copied_to_a_case_of_another_line() -> None:
    anna = seller()

    with pytest.raises(RecordDeniedError):
        commands.copy_offer(as_(anna), offer_id=sent(anna).pk, case_id=new_case(SHOPS).pk)


def test_version_that_does_not_exist_looks_like_a_foreign_one() -> None:
    with pytest.raises(RecordDeniedError):
        queries.version_card(seller(), offer().pk, 2, day=TODAY)


def test_customer_of_another_line_has_no_name_on_the_offer() -> None:
    anna = seller()
    known = offer(anna)
    Offer.objects.filter(pk=known.pk).update(customer_id=customer("Sklep", SHOPS).pk)

    assert queries.offer_row(anna, known.pk).customer is None


def test_only_expiring_and_reminding_are_open_to_a_machine() -> None:
    """Every other one sets a price or speaks to the customer (docs/05 §4).

    These only say what the clock says already.
    """
    of_offers = [one.info for one in registry if one.info.name.startswith("offers.")]

    assert of_offers
    assert {info.name for info in of_offers if not info.human_only} == {
        "offers.expire",
        "offers.remind_decision",
        "offers.remind_sending",
        "offers.remind_ending",
        # Only keeps the file of what has already gone out.
        "offers.keep_pdf",
        # Only a mail that a person has asked for: it names neither the address nor the words.
        "offers.deliver_mail",
        "offers.give_up_mail",
    }
