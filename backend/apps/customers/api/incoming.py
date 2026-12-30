"""What the screen sends. Rules of the domain (a NIP, a phone) are checked by the domain."""

from rest_framework import serializers

from apps.customers.application.merging import TAKEABLE
from apps.customers.domain.cards import (
    AddressKind,
    ConsentChannel,
    ConsentPurpose,
    ConsentSource,
    CustomerKind,
    CustomerSource,
    CustomerState,
)
from core.api.fields import UniqueList, one_of, optional_text
from core.api.serializers import StrictSerializer
from core.domain.lines import BusinessLine

_LONGEST_NOTE = 2000
# With dashes and spaces; the domain says what is a number.
_LONGEST_NUMBER = 40
_LONGEST_SEARCH = 100


class CardDataSerializer(StrictSerializer):
    kind = one_of(CustomerKind)
    name = serializers.CharField(max_length=300)
    lines = UniqueList(child=one_of(BusinessLine), allow_empty=False)
    source = one_of(CustomerSource, required=False)  # type: ignore[assignment]  # why: the name of the field shadows `Field.source`, unused here
    short_name = optional_text(100)
    nip = optional_text(_LONGEST_NUMBER)
    regon = optional_text(_LONGEST_NUMBER)
    how_to_talk = optional_text(_LONGEST_NOTE)
    referred_by = serializers.UUIDField(required=False, allow_null=True)
    payer = serializers.UUIDField(required=False, allow_null=True)


class PersonDataSerializer(StrictSerializer):
    first_name = optional_text(100)
    last_name = optional_text(100)
    role = optional_text(100)
    phone = optional_text(_LONGEST_NUMBER)
    email = optional_text(254)
    is_main = serializers.BooleanField(required=False)


class ChangedPersonSerializer(StrictSerializer):
    # The card and its version from the screen: merging moves people to another card.
    customer_id = serializers.UUIDField()
    version = serializers.IntegerField(min_value=1)
    person = PersonDataSerializer()


class AddressDataSerializer(StrictSerializer):
    kind = one_of(AddressKind)
    city = serializers.CharField(max_length=100)
    street = optional_text(200)
    postal_code = optional_text(12)


class ChangedAddressSerializer(StrictSerializer):
    customer_id = serializers.UUIDField()
    version = serializers.IntegerField(min_value=1)
    address = AddressDataSerializer()


class RemovedAddressSerializer(StrictSerializer):
    customer_id = serializers.UUIDField()
    version = serializers.IntegerField(min_value=1)


class NewCustomerSerializer(StrictSerializer):
    card = CardDataSerializer()
    owner_id = serializers.UUIDField()
    person = PersonDataSerializer(required=False, allow_null=True)


class ChangedCustomerSerializer(StrictSerializer):
    # The version that the person had on the screen.
    version = serializers.IntegerField(min_value=1)
    card = CardDataSerializer()


class OwnerSerializer(StrictSerializer):
    owner_id = serializers.UUIDField()


class ConsentDataSerializer(StrictSerializer):
    channel = one_of(ConsentChannel)
    purpose = one_of(ConsentPurpose)
    source = one_of(ConsentSource)  # type: ignore[assignment]  # why: as above
    text_version = serializers.CharField(max_length=40)
    given_at = serializers.DateTimeField()
    # The phone or the e-mail from the screen; empty for the portal.
    given_for = serializers.CharField(max_length=254, allow_blank=True)


class MergeSerializer(StrictSerializer):
    target_id = serializers.UUIDField()
    # Fields that the target takes from the card that disappears.
    taken = UniqueList(child=serializers.ChoiceField(sorted(TAKEABLE)), required=False)


class LastSeenSerializer(StrictSerializer):
    """The last card that the screen already has, as it was shown there."""

    id = serializers.UUIDField()
    name = serializers.CharField(max_length=300)


class SearchSerializer(StrictSerializer):
    text = optional_text(_LONGEST_SEARCH)
    kind = one_of(CustomerKind, required=False)
    line = one_of(BusinessLine, required=False)
    owner_id = serializers.UUIDField(required=False)
    # A merged card only leads to another one, so it is on no list.
    state = serializers.ChoiceField([CustomerState.ACTIVE, CustomerState.ARCHIVED], required=False)
    after = LastSeenSerializer(required=False)


class DuplicatesOfSerializer(StrictSerializer):
    customer = serializers.UUIDField(required=False)


class BeforeSerializer(StrictSerializer):
    before = serializers.UUIDField(required=False)
