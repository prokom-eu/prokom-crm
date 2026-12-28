"""How a view declares who may use it."""

from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from core.auth.models import StaffUser
from core.modules.api.gate import require_module
from core.permissions.application.access import require_permission


class LoggedIn(BasePermission):
    """Only for what concerns the logged-in person, e.g. their own password."""

    def has_permission(self, request: Request, view: APIView) -> bool:  # noqa: ARG002 why: DRF signature
        return isinstance(request.user, StaffUser) and request.user.is_active


class RequirePermission(LoggedIn):
    """The view names its permission in `required_permission`, e.g. "offers.send"."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        # why: no default; a view that forgot the name fails instead of answering.
        code: str = view.required_permission  # type: ignore[attr-defined]
        user = request.user
        if not isinstance(user, StaffUser):
            return False
        # why: the same refusal as in an action, so the screen gets one code for a missing right.
        require_module(type(view), user)
        require_permission(user, code)
        return True
