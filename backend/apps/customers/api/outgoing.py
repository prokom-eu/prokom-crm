"""What the team sees. Never for the customer: these answers hold notes and other customers."""

from typing import Any

from rest_framework import serializers

from apps.customers.api.fields import one_of
from apps.customers.domain.cards import (
    AddressKind,
    ConsentChannel,
    ConsentPurpose,
    ConsentSource,
    CustomerKind,
    CustomerSource,
    CustomerState,
    DuplicateReason,
)
from core.domain.lines import BusinessLine
from core.events.domain.actor import ActorKind


class AddedSerializer(serializers.Serializer[dict[str, Any]]):
    id = serializers.UUIDField()


class CustomerNameSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()


class ConsentSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    channel = one_of(ConsentChannel)
    purpose = one_of(ConsentPurpose)
    source = one_of(ConsentSource)  # type: ignore[assignment]  # why: the name of the field shadows `Field.source`, unused here
    text_version = serializers.CharField()
    given_for = serializers.CharField()
    given_at = serializers.DateTimeField()
    withdrawn_at = serializers.DateTimeField(allow_null=True)
    # The person has not said no: only the phone or the e-mail is another one.
    ended_by_new_address = serializers.BooleanField()


class PersonSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    role = serializers.CharField()
    phone = serializers.CharField()
    email = serializers.CharField()
    is_main = serializers.BooleanField()
    consents = ConsentSerializer(many=True)


class AddressSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    kind = one_of(AddressKind)
    street = serializers.CharField()
    postal_code = serializers.CharField()
    city = serializers.CharField()


class UndoableMergeSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    source = CustomerNameSerializer()  # type: ignore[assignment]  # why: as above


class CustomerSerializer(serializers.Serializer[Any]):
    # Another one than in the address when the card has been merged.
    id = serializers.UUIDField()
    version = serializers.IntegerField()
    state = one_of(CustomerState)
    kind = one_of(CustomerKind)
    name = serializers.CharField()
    short_name = serializers.CharField()
    nip = serializers.CharField()
    regon = serializers.CharField()
    lines = serializers.ListField(child=one_of(BusinessLine))
    source = one_of(CustomerSource)  # type: ignore[assignment]  # why: as above
    how_to_talk = serializers.CharField()
    owner_id = serializers.UUIDField()
    owner_name = serializers.CharField()
    referred_by = CustomerNameSerializer(allow_null=True)
    payer = CustomerNameSerializer(allow_null=True)
    people = PersonSerializer(many=True)
    addresses = AddressSerializer(many=True)
    undoable_merge = UndoableMergeSerializer(allow_null=True)


class CustomerRowSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()
    kind = one_of(CustomerKind)
    city = serializers.CharField()
    lines = serializers.ListField(child=one_of(BusinessLine))
    owner_name = serializers.CharField()


class CustomerPageSerializer(serializers.Serializer[Any]):
    rows = CustomerRowSerializer(many=True)
    has_more = serializers.BooleanField()


class HappenedSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    type = serializers.CharField()
    occurred_at = serializers.DateTimeField()
    actor_name = serializers.CharField()
    actor_kind = one_of(ActorKind)
    subject_kind = serializers.CharField()
    subject_id = serializers.UUIDField(allow_null=True)
    details = serializers.DictField()


class TimelineSerializer(serializers.Serializer[Any]):
    events = HappenedSerializer(many=True)
    has_more = serializers.BooleanField()


class DuplicatePairSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    reasons = serializers.ListField(child=one_of(DuplicateReason))
    first = CustomerNameSerializer()
    second = CustomerNameSerializer()


class DuplicatesSerializer(serializers.Serializer[Any]):
    pairs = DuplicatePairSerializer(many=True)
    has_more = serializers.BooleanField()


class PossibleOwnerSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()
    lines = serializers.ListField(child=one_of(BusinessLine))


class PossibleOwnersSerializer(serializers.Serializer[Any]):
    owners = PossibleOwnerSerializer(many=True)
