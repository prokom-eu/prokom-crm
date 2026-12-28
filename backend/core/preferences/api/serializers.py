from typing import Any

from rest_framework import serializers

from core.api.serializers import StrictSerializer
from core.preferences.models import NARROWEST_MENU, WIDEST_MENU, Preferences


class PreferencesSerializer(serializers.Serializer[Preferences]):
    theme = serializers.ChoiceField(Preferences.Theme.choices)
    palette = serializers.ChoiceField(Preferences.Palette.choices)
    text_size = serializers.ChoiceField(Preferences.TextSize.choices)
    menu_width = serializers.IntegerField(min_value=NARROWEST_MENU, max_value=WIDEST_MENU)
    menu_collapsed = serializers.BooleanField()


class PreferencesChangeSerializer(StrictSerializer, PreferencesSerializer):
    """The same fields, each of them optional."""

    def get_fields(self) -> dict[str, serializers.Field[Any, Any, Any, Any]]:
        fields = super().get_fields()
        for field in fields.values():
            field.required = False
        return fields
