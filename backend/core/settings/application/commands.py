from uuid import UUID

from core.actions.application.command import command
from core.actions.application.context import Context
from core.domain.ids import ObjectRef
from core.locks import lock_name
from core.settings.application.events import SETTING_CHANGED
from core.settings.models import Setting
from core.settings.permissions import SETTINGS_MANAGE
from core.settings.registry import settings_registry


@command(
    name="settings.change",
    description="Zmienia ustawienie firmy od tej chwili",
    permission=SETTINGS_MANAGE,
    emits=SETTING_CHANGED.name,
    idempotent=True,
    human_only=True,
)
def change_setting(ctx: Context, *, key: str, value: object) -> UUID:
    """`value` is what goes to the database as JSON, without `float`: a fraction goes as text.

    Returns the new entry of the history.
    """
    settings_registry.get(key).read(value)
    # why: two first changes at once have no common row to wait for.
    lock_name(f"setting:{key}")
    now = ctx.clock.now()
    previous = Setting.objects.filter(key=key, valid_to=None).first()
    if previous:
        # why: the clock of the server may go back, and the history has to stay in order.
        now = max(now, previous.valid_from)
        previous.valid_to = now
        previous.save(update_fields=["valid_to"])
    entry = Setting.objects.create(
        key=key, value=value, valid_from=now, changed_by=ctx.require_person()
    )
    ctx.record(SETTING_CHANGED.name, subject=ObjectRef("setting", entry.pk), data={"key": key})
    return entry.pk
