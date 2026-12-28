"""The API of a module that is off answers as if it had never been written (docs/05 §6)."""

from django.http import Http404

from core.auth.models import StaffUser
from core.modules.application.queries import is_on


def require_module(view: type, user: StaffUser | None) -> None:
    """Called by every permission of the API, so no view has to remember about it."""
    package, *place = view.__module__.split(".")
    if package == "apps" and not is_on(place[0], user):
        raise Http404
