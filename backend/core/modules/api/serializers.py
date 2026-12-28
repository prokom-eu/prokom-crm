from typing import Any

from rest_framework import serializers

from core.modules.registry import Area


class MenuItemSerializer(serializers.Serializer[dict[str, Any]]):
    module = serializers.CharField()
    label = serializers.CharField()  # type: ignore[assignment]  # why: the field shadows `Serializer.label`, unused here
    path = serializers.CharField()


class MenuAreaSerializer(serializers.Serializer[dict[str, Any]]):
    code = serializers.ChoiceField(choices=[area.name.lower() for area in Area])
    name = serializers.CharField()
    items = MenuItemSerializer(many=True)


class MenuSerializer(serializers.Serializer[dict[str, Any]]):
    areas = MenuAreaSerializer(many=True)
