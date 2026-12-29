"""Way in for programs, not people: a token in the header, on addresses from one short list.

A program never becomes a person: `request.user` stays empty, so every permission meant for people
refuses it, and `MachineOnly` refuses every person.
"""

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from core.modules.api.gate import require_module


@dataclass(frozen=True, slots=True)
class Machine:
    """A program whose token has been checked. `id` means something only to its app."""

    id: UUID


class InvalidToken(AuthenticationFailed):
    default_detail = "Token jest nieprawidłowy albo wycofany."
    default_code = "invalid_token"


class MachineToken(BaseAuthentication):
    """An app says only whose token it is, in `machine_with`."""

    def machine_with(self, token: str) -> Machine | None:
        raise NotImplementedError

    def authenticate(self, request: Request) -> tuple[None, Machine] | None:
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token:
            return None
        machine = self.machine_with(token)
        if machine is None:
            raise InvalidToken
        return None, machine

    def authenticate_header(self, request: Request) -> str:  # noqa: ARG002 why: DRF signature
        # why: with this header DRF answers 401 and not 403.
        return "Bearer"


class MachineOnly(BasePermission):
    def has_permission(self, request: Request, view: APIView) -> bool:
        if not isinstance(request.auth, Machine):
            return False
        require_module(type(view), None)
        return True


def machine_of(request: Request) -> Machine:
    """The program that asks; `MachineOnly` has already checked that there is one."""
    machine: Any = request.auth
    if not isinstance(machine, Machine):
        raise InvalidToken
    return machine
