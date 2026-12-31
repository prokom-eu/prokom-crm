from typing import Any

from rest_framework import serializers

from apps.capture.application.writing import LONGEST_PHONE, LONGEST_REASON, LONGEST_TEXT
from apps.capture.domain.draft import DraftState, Missing
from core.api.fields import MomentField, one_of, optional_text
from core.api.serializers import StrictSerializer
from core.domain.lines import BusinessLine


class NewDraftSerializer(StrictSerializer):
    """Nothing is required: it has to be saved in a few seconds."""

    text = optional_text(LONGEST_TEXT)
    phone = optional_text(LONGEST_PHONE)
    waits_today = serializers.BooleanField(required=False)
    # When it was written, for a draft that waited on the phone for a network.
    captured_at = MomentField(required=False)
    # Who wrote it. Another person may have logged in to that browser since then.
    author_id = serializers.UUIDField(required=False)


class WholeDraftSerializer(StrictSerializer):
    """All of it, because a field left out by mistake would clear what somebody has written."""

    text = serializers.CharField(allow_blank=True, max_length=LONGEST_TEXT)
    phone = serializers.CharField(allow_blank=True, max_length=LONGEST_PHONE)
    waits_today = serializers.BooleanField()


class ChangedDraftSerializer(StrictSerializer):
    # The version that the person had on the screen.
    version = serializers.IntegerField(min_value=1)
    draft = WholeDraftSerializer()


class HolderSerializer(StrictSerializer):
    holder_id = serializers.UUIDField()


class RejectionSerializer(StrictSerializer):
    # The version that the person had on the screen.
    version = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(max_length=LONGEST_REASON)


class DraftFileSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()
    media_type = serializers.CharField()


class DraftCustomerSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()


class DraftResultSerializer(serializers.Serializer[Any]):
    # "customer", "case" or "task".
    kind = serializers.CharField()
    id = serializers.UUIDField()


class DraftSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    version = serializers.IntegerField()
    state = one_of(DraftState)
    text = serializers.CharField()
    phone = serializers.CharField()
    waits_today = serializers.BooleanField()
    captured_at = serializers.DateTimeField()
    author_id = serializers.UUIDField()
    author_name = serializers.CharField()
    holder_id = serializers.UUIDField()
    holder_name = serializers.CharField()
    # Why it was rejected.
    reason = serializers.CharField()
    # What it has become.
    result = DraftResultSerializer(allow_null=True)
    files = DraftFileSerializer(many=True)
    missing = serializers.ListField(child=one_of(Missing))
    # Recognised without AI, so the screen marks them "sprawdź".
    nips = serializers.ListField(child=serializers.CharField())
    phones = serializers.ListField(child=serializers.CharField())
    customers = DraftCustomerSerializer(many=True)


class ReminderHourSerializer(StrictSerializer):
    # On the clock of the company, e.g. "16:00".
    at = serializers.TimeField(format="%H:%M", input_formats=["%H:%M"])


class DraftPageSerializer(serializers.Serializer[Any]):
    drafts = DraftSerializer(many=True)
    has_more = serializers.BooleanField()


class DraftHolderSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()
    lines = serializers.ListField(child=one_of(BusinessLine))


class DraftHoldersSerializer(serializers.Serializer[Any]):
    holders = DraftHolderSerializer(many=True)
