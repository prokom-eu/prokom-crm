from core.auth.models import StaffUser
from core.domain.ids import ObjectRef
from core.files.registry import FileOwner, file_owners
from core.modules.application.queries import is_on
from core.permissions.application.access import has_permission
from core.permissions.application.records import RecordDeniedError, get_visible


def owner_seen_by(user: StaffUser, record: ObjectRef) -> FileOwner:
    """The same refusal for every reason, so nobody learns which files and records exist."""
    owner = file_owners.find(record.kind)
    if owner is None or not is_on(owner.module, user) or not has_permission(user, owner.view):
        raise RecordDeniedError
    get_visible(user, owner.model._default_manager.all(), record.id)
    return owner


def owner_changed_by(user: StaffUser, record: ObjectRef) -> FileOwner:
    owner = owner_seen_by(user, record)
    if not has_permission(user, owner.change):
        raise RecordDeniedError
    return owner
