from typing import Any

from rest_framework import serializers

from core.api.serializers import StrictSerializer
from core.feedback.application.commands import LONGEST_TEXT, SCREEN


class NewFeedbackSerializer(StrictSerializer):
    screen = serializers.RegexField(rf"^{SCREEN.pattern}\Z")
    text = serializers.CharField(max_length=LONGEST_TEXT)


class SentFeedbackSerializer(serializers.Serializer[dict[str, Any]]):
    id = serializers.UUIDField()
