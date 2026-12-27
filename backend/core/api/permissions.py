from typing import TYPE_CHECKING

from rest_framework.permissions import BasePermission

from core.api import public_endpoints

if TYPE_CHECKING:
    # why: DRF loads this class while importing `rest_framework.views`, so a real import is a cycle.
    from rest_framework.request import Request
    from rest_framework.views import APIView


class DenyUnlessPublic(BasePermission):
    """Default permission: a view that declares nothing answers only when it is listed as public."""

    def has_permission(self, request: Request, view: APIView) -> bool:  # noqa: ARG002 why: DRF signature
        route = request.resolver_match
        return route is not None and route.view_name in public_endpoints.PUBLIC_ENDPOINTS
