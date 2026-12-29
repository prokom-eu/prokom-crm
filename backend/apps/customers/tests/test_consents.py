"""A yes of a person: channel, purpose, date and source (step 1.1, KA 4)."""

from dataclasses import replace
from datetime import timedelta

import pytest

from apps.customers.application.commands import (
    archive_customer,
    give_consent,
    withdraw_consent,
)
from apps.customers.application.dto import ConsentData
from apps.customers.application.errors import (
    ConsentExistsError,
    ConsentWithdrawnError,
    CustomerClosedError,
    InvalidConsentError,
)
from apps.customers.application.queries import customer_card
from apps.customers.domain.cards import ConsentChannel, ConsentPurpose, ConsentSource
from apps.customers.models import Consent, Contact
from apps.customers.tests.builders import ANNA, SHOPS, as_, boss, customer, seller
from core.auth.tests.builders import NOW
from core.permissions.application.records import RecordDeniedError

pytestmark = pytest.mark.django_db
YES = ConsentData(
    channel=ConsentChannel.EMAIL,
    purpose=ConsentPurpose.ADVERTISING,
    source=ConsentSource.IN_PERSON,
    text_version="2027-01",
    given_at=NOW - timedelta(days=1),
)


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
    give_consent(as_(boss()), contact_id=anna.pk, consent=replace(YES, channel=ConsentChannel.SMS))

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
