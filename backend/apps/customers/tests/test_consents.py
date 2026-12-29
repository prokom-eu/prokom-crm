"""A yes of a person: channel, purpose, date and source (step 1.1, KA 4)."""

from dataclasses import replace
from datetime import timedelta

import pytest

from apps.customers.application.commands import (
    archive_customer,
    give_consent,
    withdraw_consent,
)
from apps.customers.application.dto import PersonData
from apps.customers.application.errors import (
    ConsentExistsError,
    ConsentForOtherAddressError,
    ConsentOlderThanWithdrawalError,
    ConsentWithdrawnError,
    ConsentWithoutAddressError,
    CustomerClosedError,
    InvalidConsentError,
)
from apps.customers.application.queries import customer_card
from apps.customers.domain.cards import ConsentChannel
from apps.customers.models import Consent, Contact
from apps.customers.tests.builders import (
    ANNA,
    SHOPS,
    YES,
    YES_BY_SMS,
    as_,
    boss,
    change,
    customer,
    seller,
)
from core.auth.tests.builders import NOW
from core.events.models import Event
from core.permissions.application.records import RecordDeniedError

pytestmark = pytest.mark.django_db


@pytest.fixture
def anna() -> Contact:
    return customer(person=ANNA).contacts.get()


def test_consent_taken_back_stays_in_the_history(anna: Contact) -> None:
    first = give_consent(as_(boss()), contact_id=anna.pk, consent=YES)
    withdraw_consent(as_(boss()), consent_id=first)
    second = give_consent(as_(boss()), contact_id=anna.pk, consent=replace(YES, given_at=NOW))

    (person,) = customer_card(boss(), anna.customer.pk).people

    assert [(one.id, one.withdrawn_at) for one in person.consents] == [
        (second, None),
        (first, NOW),
    ]
    assert (person.consents[1].source, person.consents[1].given_at) == (YES.source, YES.given_at)


def test_each_channel_needs_its_own_yes(anna: Contact) -> None:
    give_consent(as_(boss()), contact_id=anna.pk, consent=YES)
    give_consent(as_(boss()), contact_id=anna.pk, consent=YES_BY_SMS)

    with pytest.raises(ConsentExistsError):
        give_consent(as_(boss()), contact_id=anna.pk, consent=YES)
    assert Consent.objects.count() == 2


@pytest.mark.parametrize("wrong", [{"given_at": NOW + timedelta(minutes=1)}, {"text_version": " "}])
def test_consent_without_a_text_or_from_the_future_is_refused(
    anna: Contact, wrong: dict[str, object]
) -> None:
    with pytest.raises(InvalidConsentError):
        give_consent(
            as_(boss()),
            contact_id=anna.pk,
            consent=replace(YES, **wrong),  # type: ignore[arg-type]  # why: fields from the table
        )


def test_person_may_say_no_also_when_the_card_is_in_the_archive(anna: Contact) -> None:
    given = give_consent(as_(boss()), contact_id=anna.pk, consent=YES)
    archive_customer(as_(boss()), customer_id=anna.customer.pk)

    withdraw_consent(as_(boss()), consent_id=given)

    assert Consent.objects.get().withdrawn_at == NOW
    with pytest.raises(ConsentWithdrawnError):
        withdraw_consent(as_(boss()), consent_id=given)
    with pytest.raises(CustomerClosedError):
        give_consent(as_(boss()), contact_id=anna.pk, consent=YES)


def test_consents_of_a_foreign_customer_are_closed() -> None:
    contact = customer("Sklep", SHOPS, person=ANNA).contacts.get()
    given = give_consent(as_(boss()), contact_id=contact.pk, consent=YES)
    stranger = seller()

    with pytest.raises(RecordDeniedError):
        give_consent(as_(stranger), contact_id=contact.pk, consent=YES)
    with pytest.raises(RecordDeniedError):
        withdraw_consent(as_(stranger), consent_id=given)


def test_old_paper_does_not_undo_a_later_no(anna: Contact) -> None:
    given = give_consent(as_(boss()), contact_id=anna.pk, consent=YES)
    withdraw_consent(as_(boss()), consent_id=given)

    with pytest.raises(ConsentOlderThanWithdrawalError):
        give_consent(as_(boss()), contact_id=anna.pk, consent=YES)


def test_consent_is_for_one_address_and_ends_with_it(anna: Contact) -> None:
    portal = replace(YES, channel=ConsentChannel.PORTAL, given_for="")
    for consent in (YES, YES_BY_SMS, portal):
        give_consent(as_(boss()), contact_id=anna.pk, consent=consent)

    change(anna, replace(ANNA, email="jan@przyklad.pl"))

    ended = Consent.objects.exclude(withdrawn_at=None).get()
    assert (ended.channel, ended.given_for) == ("EMAIL", "anna@przyklad.pl")
    assert ended.ended_by_new_address
    event = Event.objects.get(type="customer.contact.changed")
    assert event.payload["data"]["ended_consents"] == [str(ended.pk)]


def test_consent_for_a_channel_without_an_address_is_refused() -> None:
    contact = customer(person=PersonData(first_name="Jan")).contacts.get()

    with pytest.raises(ConsentWithoutAddressError):
        give_consent(as_(boss()), contact_id=contact.pk, consent=YES)


def test_consent_given_for_an_old_address_does_not_pass_to_the_new_one(anna: Contact) -> None:
    change(anna, replace(ANNA, email="jan@przyklad.pl"))

    with pytest.raises(ConsentForOtherAddressError):
        give_consent(as_(boss()), contact_id=anna.pk, consent=YES)
    assert not Consent.objects.exists()


def test_paper_for_a_corrected_phone_can_be_written_down_again(anna: Contact) -> None:
    """The end of a consent for a wrong number says nothing about the right one."""
    give_consent(as_(boss()), contact_id=anna.pk, consent=YES_BY_SMS)
    change(anna, replace(ANNA, phone="600 000 002"))

    again = replace(YES_BY_SMS, given_for="+48600000002")
    given = give_consent(as_(boss()), contact_id=anna.pk, consent=again)

    assert Consent.objects.get(withdrawn_at=None).pk == given


def test_no_of_the_person_counts_also_for_a_new_address(anna: Contact) -> None:
    given = give_consent(as_(boss()), contact_id=anna.pk, consent=YES)
    withdraw_consent(as_(boss()), consent_id=given)
    change(anna, replace(ANNA, email="jan@przyklad.pl"))

    with pytest.raises(ConsentOlderThanWithdrawalError):
        give_consent(
            as_(boss()), contact_id=anna.pk, consent=replace(YES, given_for="jan@przyklad.pl")
        )
