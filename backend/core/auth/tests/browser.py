"""A browser of one employee: cookies, CSRF and the authenticator application on the phone."""

from datetime import timedelta
from typing import Any

import pyotp
from django.conf import settings
from django.utils import timezone
from rest_framework.test import APIClient

from core.auth.application.totp import begin_enrollment, confirm_enrollment
from core.auth.models import StaffUser
from core.auth.tests.builders import PASSWORD
from core.calendar.clock import FixedClock

AUTH = "/api/v1/auth"


class Phone:
    """The authenticator application. Codes come from the current (possibly frozen) time."""

    def __init__(self, secret: str) -> None:
        self._totp = pyotp.TOTP(secret)

    def code(self) -> str:
        return self._totp.at(timezone.now())  # noqa: TID251 why: the phone has its own clock


def enrolled_phone(user: StaffUser) -> tuple[Phone, list[str]]:
    """Turned on a moment ago, so the current code is still unused."""
    earlier = FixedClock(timezone.now() - timedelta(minutes=5))  # noqa: TID251 why: as above
    secret = begin_enrollment(user).secret
    codes = confirm_enrollment(user, pyotp.TOTP(secret).at(earlier.now()), clock=earlier)
    return Phone(secret), codes


class Browser(APIClient):
    """Sends the CSRF token the way the panel does, and has CSRF checks turned on."""

    def __init__(self) -> None:
        super().__init__(enforce_csrf_checks=True)
        self.origin = settings.PANEL_ORIGIN
        self.get(f"{AUTH}/session")

    def send(self, address: str, data: object = None, *, method: str = "post") -> Any:
        token = self.cookies["csrftoken"].value
        send = getattr(self, method)
        headers = {"X-CSRFToken": token, "Origin": self.origin}
        return send(f"{AUTH}/{address}", data or {}, format="json", headers=headers)

    def give_password(self, user: StaffUser, password: str = PASSWORD) -> Any:
        return self.send("login", {"email": user.email, "password": password})

    def log_in(self, user: StaffUser, phone: Phone) -> None:
        self.give_password(user)
        response = self.send("second-factor/totp", {"code": phone.code()})
        assert response.status_code == 200, response.content

    def is_logged_in(self) -> bool:
        return bool(self.get(f"{AUTH}/me").status_code == 200)

    def session_id(self) -> str:
        return self.cookies["sessionid"].value


def logged_in(user: StaffUser) -> tuple[Browser, Phone]:
    phone, _ = enrolled_phone(user)
    browser = Browser()
    browser.log_in(user, phone)
    return browser, phone
