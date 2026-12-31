from typing import TYPE_CHECKING

from django.db.models import QuerySet

from core.auth.models import StaffUser
from core.modules.registry import Module
from core.permissions.registry import Permission

if TYPE_CHECKING:
    from apps.ai_gateway.models import AiCall

AI_USE = "ai_gateway.use"
# Off until the owner turns it on, whatever the provider in the settings is.
MODULE = Module("ai_gateway", "Bramka AI", on_from_start=False)
# why: only the owner of the system. Every question costs money and sends data out of the company.
USE = Permission(AI_USE, "Pytania do modelu AI", frozenset())


def calls_of(user: StaffUser, calls: QuerySet[AiCall]) -> QuerySet[AiCall]:
    return calls.filter(asked_by=user)
