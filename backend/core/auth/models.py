"""Accounts of employees (docs/05 §1). Customers have separate accounts in `apps/portal`."""

from collections.abc import Iterator
from typing import ClassVar

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models.functions import Lower
from django.utils.crypto import salted_hmac

from core.domain.ids import new_id
from core.permissions.roles import Role


class StaffUser(AbstractBaseUser):
    id = models.UUIDField(primary_key=True, default=new_id, editable=False)
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=150)
    role = models.CharField(max_length=20, choices=[(role.value, role.value) for role in Role])
    is_active = models.BooleanField(default=True)
    # Part of every session: raising it ends all sessions of this person at once.
    session_version = models.PositiveIntegerField(default=0)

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

    user = models.OneToOneField(StaffUser, on_delete=models.CASCADE, primary_key=True)
    encrypted_secret = models.TextField()
    confirmed_at = models.DateTimeField(null=True)
    # Number of the 30-second period of the last accepted code; earlier codes are refused.
    last_used_step = models.BigIntegerField(default=0)


class RecoveryCode(models.Model):
    id = models.UUIDField(primary_key=True, default=new_id, editable=False)
    user = models.ForeignKey(StaffUser, on_delete=models.CASCADE, related_name="recovery_codes")
    code_hash = models.CharField(max_length=128)
    used_at = models.DateTimeField(null=True)


class Passkey(models.Model):
    """A passkey (WebAuthn): a security key, a phone or a computer with a fingerprint reader."""

    id = models.UUIDField(primary_key=True, default=new_id, editable=False)
    user = models.ForeignKey(StaffUser, on_delete=models.CASCADE, related_name="passkeys")
    name = models.CharField(max_length=60)
    credential_id = models.BinaryField(unique=True)
    # The public key in the format of WebAuthn. There is nothing secret in it.
    credential_data = models.BinaryField()
    # Grows with every use of a physical key. A value that does not grow means a copied key.
    sign_count = models.PositiveBigIntegerField(default=0)
    created_at = models.DateTimeField()


class Throttle(models.Model):
    """Attempts counted for one account or one address. The key is a digest, not the address."""

    key = models.CharField(primary_key=True, max_length=64)
    count = models.PositiveIntegerField()
    window_started = models.DateTimeField()
    blocked_until = models.DateTimeField(null=True)


class SecurityEvent(models.Model):
    """Who did what, to whom and when. The event log of step 0.4 takes this over (docs/16 S14)."""

    id = models.UUIDField(primary_key=True, default=new_id, editable=False)
    type = models.CharField(max_length=60)
    occurred_at = models.DateTimeField()
    actor = models.ForeignKey(StaffUser, null=True, on_delete=models.PROTECT, related_name="+")
    subject = models.ForeignKey(StaffUser, null=True, on_delete=models.PROTECT, related_name="+")
    details = models.JSONField(default=dict)
