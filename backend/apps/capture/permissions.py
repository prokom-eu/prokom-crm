from django.db.models import Q, QuerySet

from apps.capture.models import Draft
from core.auth.models import StaffUser
from core.dataclass.classes import DataClass
from core.files.registry import FileOwner
from core.modules.registry import Area, MenuItem, Module
from core.permissions.registry import Permission
from core.permissions.roles import Role

CAPTURE_USE = "capture.use"
# why: no roles, so only the owner of the system: here are drafts of everybody.
CAPTURE_OVERSEE = "capture.oversee"
DRAFT = "draft"

MODULE = Module(
    "capture",
    "Szybki zapis",
    # why: the panel shows the button "Szybko" to whoever has this entry.
    menu=(MenuItem("Do uzupełnienia", "/szybko", Area.TODAY, CAPTURE_USE),),
    on_from_start=True,
)
PERMISSIONS = (
    Permission(CAPTURE_USE, "Szybki zapis i kończenie szkiców", {Role.SALES}),
    Permission(CAPTURE_OVERSEE, "Szkice, których nikt nie dokończył", frozenset()),
)


def drafts_of(user: StaffUser, drafts: QuerySet[Draft]) -> QuerySet[Draft]:
    """Not of the whole line: until it is finished, a draft is a note between two people."""
    return drafts.filter(Q(author=user) | Q(holder=user))


FILES = FileOwner(
    kind=DRAFT,
    model=Draft,
    module=MODULE.code,
    view=CAPTURE_USE,
    change=CAPTURE_USE,
    data_class=DataClass.CONFIDENTIAL,
)
