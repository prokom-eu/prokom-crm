"""Which modules are on: for one person, or for the whole company (docs/05 §6)."""

from django.db.models import Q

from core.auth.models import StaffUser
from core.modules.models import ModuleSwitch
from core.modules.registry import modules


def modules_on(user: StaffUser | None) -> frozenset[str]:
    """The switch of the person wins with the one of the company, and that one with the start.

    Without a person only the company counts, e.g. for a page opened from a link.
    """
    company, own = _switches(user)
    return frozenset(
        module.code
        for module in modules
        if own.get(module.code, company.get(module.code, module.on_from_start))
    )


def is_on(module: str, user: StaffUser | None) -> bool:
    return modules.get(module).code in modules_on(user)


def _switches(user: StaffUser | None) -> tuple[dict[str, bool], dict[str, bool]]:
    company: dict[str, bool] = {}
    own: dict[str, bool] = {}
    whose = Q(user=None) | Q(user=user) if user else Q(user=None)
    for switch in ModuleSwitch.objects.filter(whose):
        (own if switch.user_id else company)[switch.module] = switch.enabled
    return company, own
