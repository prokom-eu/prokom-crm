from typing import Any

from rest_framework import serializers

from core.api.serializers import StrictSerializer
from core.auth.application.login import SecondFactor
from core.auth.models import Passkey
from core.permissions.roles import Role

LONGEST_PASSWORD = 200


class PasswordField(serializers.CharField):
    def __init__(self) -> None:
        # why: a space at the end is a part of the password.
        super().__init__(max_length=LONGEST_PASSWORD, trim_whitespace=False, write_only=True)


class LoginSerializer(StrictSerializer):
    email = serializers.EmailField()
    password = PasswordField()


class CodeSerializer(StrictSerializer):
    code = serializers.CharField(max_length=30)


class PasskeyAnswerSerializer(StrictSerializer):
    credential = serializers.DictField()


class NewPasskeySerializer(StrictSerializer):
    name = serializers.CharField(max_length=60)
    credential = serializers.DictField()


class ChangePasswordSerializer(StrictSerializer):
    current_password = PasswordField()
    new_password = PasswordField()


class EmptySerializer(StrictSerializer):
    """For actions without data: whatever somebody sends is an error."""


class SessionSerializer(serializers.Serializer[dict[str, Any]]):
    state = serializers.ChoiceField(
        choices=["anonymous", "enrollment", "second_factor", "logged_in"]
    )
    methods = serializers.ListField(child=serializers.ChoiceField(choices=list(SecondFactor)))


class EnrollmentSerializer(serializers.Serializer[Any]):
    secret = serializers.CharField()
    uri = serializers.CharField()


class RecoveryCodesSerializer(serializers.Serializer[dict[str, Any]]):
    codes = serializers.ListField(child=serializers.CharField())


class PasskeyOptionsSerializer(serializers.Serializer[dict[str, Any]]):
    """Passed without changes to `navigator.credentials`."""

    publicKey = serializers.DictField()  # noqa: N815 why: name from WebAuthn


class PasskeySerializer(serializers.ModelSerializer[Passkey]):
    class Meta:
        model = Passkey
        fields = ("id", "name", "created_at")


class MeSerializer(serializers.Serializer[dict[str, Any]]):
    id = serializers.UUIDField()
    email = serializers.EmailField()
    full_name = serializers.CharField()
    role = serializers.ChoiceField(choices=list(Role))
    permissions = serializers.ListField(child=serializers.CharField())
    lines = serializers.ListField(child=serializers.CharField())
