"""Accounts of employees (docs/05 §1). Customers have separate accounts in `apps/portal`."""

from collections.abc import Iterator
from typing import ClassVar

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models.functions import Lower
from django.utils.crypto import salted_hmac
from django.utils.translation import gettext_lazy as _

from core.dataclass.fields import confidential, internal, never_for_ai
from core.domain.ids import new_id
from core.permissions.roles import Role


class StaffUser(AbstractBaseUser):
    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    email = confidential(models.EmailField(unique=True))
    full_name = internal(models.CharField(max_length=150))
    # The role and the state of an account say whom to attack, as its history does.
    role = never_for_ai(
        models.CharField(max_length=20, choices=[(role.value, role.value) for role in Role])
    )
    is_active = never_for_ai(models.BooleanField(default=True))
    # Both come from Django and are repeated only to say how secret they are.
    password = never_for_ai(models.CharField(_("password"), max_length=128))
    last_login = never_for_ai(models.DateTimeField(_("last login"), blank=True, null=True))
    # Part of every session: raising it ends all sessions of this person at once.
    session_version = never_for_ai(models.PositiveIntegerField(default=0))

    objects = BaseUserManager["StaffUser"]()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: ClassVar[list[str]] = ["full_name", "role"]

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            # why: logging in looks for the address in lower case only.
            models.CheckConstraint(
                condition=models.Q(email=Lower("email")), name="staffuser_email_is_lower_case"
            )
        ]

    def __str__(self) -> str:
        # why: Django shows the e-mail here, and this text ends up in logs and error messages.
        return f"StaffUser {self.pk}"

    def get_session_auth_hash(self) -> str:
        return self._session_hash()

    def get_session_auth_fallback_hash(self) -> Iterator[str]:
        for secret in settings.SECRET_KEY_FALLBACKS:
            yield self._session_hash(secret)

    def _session_hash(self, secret: str | bytes | None = None) -> str:
        value = f"{self.password}:{self.session_version}"
        return salted_hmac("core.auth.session", value, secret, algorithm="sha256").hexdigest()


class TotpDevice(models.Model):
    """The authenticator application of one person. It works after `confirmed_at` is set."""

    user = never_for_ai(models.OneToOneField(StaffUser, on_delete=models.CASCADE, primary_key=True))
    encrypted_secret = never_for_ai(models.TextField())
    confirmed_at = never_for_ai(models.DateTimeField(null=True))
    # Number of the 30-second period of the last accepted code; earlier codes are refused.
    last_used_step = never_for_ai(models.BigIntegerField(default=0))


class RecoveryCode(models.Model):
    id = never_for_ai(models.UUIDField(primary_key=True, default=new_id, editable=False))
    user = never_for_ai(
        models.ForeignKey(StaffUser, on_delete=models.CASCADE, related_name="recovery_codes")
    )
    code_hash = never_for_ai(models.CharField(max_length=128))
    used_at = never_for_ai(models.DateTimeField(null=True))


class Passkey(models.Model):
    """A passkey (WebAuthn): a security key, a phone or a computer with a fingerprint reader."""

    id = never_for_ai(models.UUIDField(primary_key=True, default=new_id, editable=False))
    user = never_for_ai(
        models.ForeignKey(StaffUser, on_delete=models.CASCADE, related_name="passkeys")
    )
    name = never_for_ai(models.CharField(max_length=60))
    credential_id = never_for_ai(models.BinaryField(unique=True))
    # The public key in the format of WebAuthn. There is nothing secret in it.
    credential_data = never_for_ai(models.BinaryField())
    # Grows with every use of a physical key. A value that does not grow means a copied key.
    sign_count = never_for_ai(models.PositiveBigIntegerField(default=0))
    created_at = never_for_ai(models.DateTimeField())


class Throttle(models.Model):
    """Attempts counted for one account or one address. The key is a digest, not the address."""

    key = never_for_ai(models.CharField(primary_key=True, max_length=64))
    count = never_for_ai(models.PositiveIntegerField())
    window_started = never_for_ai(models.DateTimeField())
    blocked_until = never_for_ai(models.DateTimeField(null=True))


class LoginAddress(models.Model):
    """Where a refused login came from.

    An address is personal data, and nothing can be removed from the event log. So the log keeps
    what happened, and the address waits here until its time is over (docs/16 S28).
    """

    event_id = never_for_ai(models.UUIDField(primary_key=True, editable=False))
    address = never_for_ai(models.TextField())
    occurred_at = never_for_ai(models.DateTimeField())
