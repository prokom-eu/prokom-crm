"""How `shared/openapi.yaml` describes logging in to the panel."""

from typing import Any

from django.conf import settings
from drf_spectacular.extensions import OpenApiAuthenticationExtension


class StaffSessionScheme(OpenApiAuthenticationExtension):  # type: ignore[no-untyped-call]  # why: the library registers subclasses without types
    target_class = "core.auth.api.authentication.StaffSessionAuthentication"
    name = "staffSession"

    def get_security_definition(self, auto_schema: Any) -> dict[str, str]:  # noqa: ARG002 why: signature of the library
        return {"type": "apiKey", "in": "cookie", "name": settings.SESSION_COOKIE_NAME}
