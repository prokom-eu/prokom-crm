"""Personal look of the panel. It is not an action: it concerns nothing but the person's own screen,
so it leaves no trace in the event log."""

from collections.abc import Mapping
from typing import Any

from core.auth.models import StaffUser
from core.preferences.models import Preferences


def preferences_of(user: StaffUser) -> Preferences:
    return Preferences.objects.filter(user=user).first() or Preferences(user=user)


def change_preferences(user: StaffUser, changes: Mapping[str, Any]) -> Preferences:
    """Only what is named changes, so a phone does not undo what was chosen on a computer."""
    # why: it locks the row and repeats after a clash, so choices made at once both stay.
    return Preferences.objects.update_or_create(user=user, defaults=changes)[0]
