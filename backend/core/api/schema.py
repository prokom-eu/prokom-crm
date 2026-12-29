"""How `shared/openapi.yaml` describes the way in for programs."""

from typing import Any

from drf_spectacular.extensions import OpenApiAuthenticationExtension


class MachineTokenScheme(OpenApiAuthenticationExtension):  # type: ignore[no-untyped-call]  # why: the library registers subclasses without types
    target_class = "core.api.machines.MachineToken"
    name = "machineToken"
    match_subclasses = True

    def get_security_definition(self, auto_schema: Any) -> dict[str, str]:  # noqa: ARG002 why: signature of the library
        return {"type": "http", "scheme": "bearer"}
