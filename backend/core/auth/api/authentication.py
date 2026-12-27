"""Who is asking. The only way into the API of the panel."""

from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import PermissionDenied
from rest_framework.request import Request

from core.auth.api.sessions import logged_in_person
from core.auth.models import StaffUser


class CsrfFailed(PermissionDenied):
    default_detail = "Odśwież stronę i spróbuj ponownie."
    default_code = "csrf_failed"


class StaffSessionAuthentication(SessionAuthentication):
    def authenticate(self, request: Request) -> tuple[StaffUser, None] | None:
        # why: DRF checks CSRF only for logged-in people, but another page could also log the
        # victim into the account of the attacker.
        try:
            self.enforce_csrf(request)
        except PermissionDenied as error:
            raise CsrfFailed from error
        user = logged_in_person(request._request)
        return (user, None) if user else None

    def authenticate_header(self, request: Request) -> str:  # noqa: ARG002 why: DRF signature
        # why: with this header DRF answers 401 to nobody and 403 to a person without the right.
        return "Session"
