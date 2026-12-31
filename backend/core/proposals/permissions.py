from typing import TYPE_CHECKING

from django.db.models import QuerySet

from core.auth.models import StaffUser
from core.permissions.registry import Permission
from core.permissions.roles import Role

if TYPE_CHECKING:
    from core.proposals.models import Proposal

PROPOSALS_USE = "proposals.use"
# The proposed action keeps its own right, so this one opens nothing by itself.
USE = Permission(PROPOSALS_USE, "Propozycje do decyzji", {Role.SALES})


def proposals_of(user: StaffUser, proposals: QuerySet[Proposal]) -> QuerySet[Proposal]:
    """A proposal may quote a customer, so only the person who has asked for it sees it."""
    return proposals.filter(made_for=user)
