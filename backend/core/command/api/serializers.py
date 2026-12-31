from typing import Any

from rest_framework import serializers

from core.api.fields import one_of
from core.api.serializers import StrictSerializer
from core.command.domain.sentence import Need, Proposal, Warned
from core.search.application.queries import LONGEST


class SentenceSerializer(StrictSerializer):
    text = serializers.CharField(max_length=LONGEST, allow_blank=True)


class ProposedNameSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()


class ProposedAmountSerializer(serializers.Serializer[Any]):
    net = serializers.DecimalField(source="net.amount", max_digits=12, decimal_places=2)
    vat = serializers.DecimalField(source="vat.amount", max_digits=12, decimal_places=2)
    gross = serializers.DecimalField(source="gross.amount", max_digits=12, decimal_places=2)


class ProposalSerializer(serializers.Serializer[Proposal]):
    # Not a closed list: the core does not know which apps there are.
    kind = serializers.CharField()
    text = serializers.CharField()
    customer = ProposedNameSerializer(allow_null=True)
    # Who is named there. Empty: the sentence names only the customer.
    person = serializers.CharField()
    # Empty: the person who is asking.
    assignee = ProposedNameSerializer(allow_null=True)
    at = serializers.DateTimeField(allow_null=True)
    warning = one_of(Warned, allow_null=True)
    needs = serializers.ListField(child=one_of(Need))
    amount = ProposedAmountSerializer(allow_null=True)
    # A phone or a NIP.
    number = serializers.CharField()


class ProposalsSerializer(serializers.Serializer[Any]):
    proposals = ProposalSerializer(many=True)
