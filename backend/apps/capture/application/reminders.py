"""Reminders about drafts: when they are due, and the hour that each person likes."""

from datetime import time

from apps.capture.domain.reminders import USUAL_HOUR, when_to_remind
from apps.capture.models import Draft, ReminderHour
from apps.capture.permissions import CAPTURE_USE
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.permissions.application.access import require_permission
from core.settings.application.company import company_calendar


def reminder_hour_of(user: StaffUser) -> time:
    require_permission(user, CAPTURE_USE)
    return _hour_of(user)


def change_reminder_hour(user: StaffUser, at: time) -> None:
    """It is not an action: it concerns nothing but the messages of this person.

    It counts from the next draft, so a reminder that is already planned does not get lost.
    """
    require_permission(user, CAPTURE_USE)
    ReminderHour.objects.update_or_create(user=user, defaults={"at": at})


def plan_reminder(ctx: Context, draft: Draft) -> None:
    draft.remind_at = when_to_remind(
        company_calendar(),
        ctx.clock.now(),
        _hour_of(draft.holder),
        waits_today=draft.waits_today,
    )


def _hour_of(user: StaffUser) -> time:
    chosen = ReminderHour.objects.filter(user=user).first()
    return chosen.at if chosen else USUAL_HOUR
