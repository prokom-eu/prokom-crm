from typing import Any

from rest_framework import serializers

from core.api.serializers import StrictSerializer


class NewFeedbackSerializer(StrictSerializer):
    # A path of our panel, without parameters: they may hold personal data.
    screen = serializers.RegexField(r"^/(?!/)[A-Za-z0-9/_-]*$", max_length=200)
    text = serializers.CharField(max_length=2000)


class SentFeedbackSerializer(serializers.Serializer[dict[str, Any]]):
    id = serializers.UUIDField()
