"""Who may use which endpoint. A new endpoint without a row here stops CI (docs/21 §2, step 0.3)."""

from collections.abc import Iterator

import pytest
import time_machine
from django.urls import URLPattern, URLResolver, get_resolver

from apps.bridge.models import BridgeClient
from apps.bridge.permissions import MODULE as BRIDGE
from apps.capture.permissions import MODULE as CAPTURE
from apps.capture.tests.builders import draft_with_everything
from apps.cases.permissions import MODULE as CASES
from apps.cases.tests.builders import case_with_everything
from apps.catalog.permissions import MODULE as CATALOG
from apps.catalog.tests.builders import catalog_with_everything
from apps.customers.tests.builders import customer_with_everything
from apps.offers.permissions import MODULE as OFFERS
from apps.offers.tests.builders import offer_with_everything
from apps.tasks.permissions import MODULE as TASKS
from apps.tasks.tests.builders import work_with_everything
from apps.today.permissions import MODULE as TODAY
from core.api.public_endpoints import MACHINE_ENDPOINTS
from core.auth.models import Passkey, StaffUser
from core.auth.tests.browser import Browser, enrolled_phone
from core.auth.tests.builders import NOW, staff
from core.auth.tests.software_key import SoftwareKey
from core.dataclass.classes import DataClass
from core.files.models import StoredFile
from core.files.permissions import FILES_USE
from core.files.tests.builders import OWNER_KIND, customer_of, register_file_owner
from core.modules.registry import modules
from core.permissions.roles import Role
from tests.fakes import MemoryStorage

KEY = SoftwareKey()
ANONYMOUS = "anonymous"
HALF_WAY = "half way"
LOGGED_IN = {role.value for role in Role}
EVERYBODY = LOGGED_IN | {ANONYMOUS, HALF_WAY}
KNOWN_PERSON = LOGGED_IN | {HALF_WAY}
OWNER = {Role.OWNER.value}
SELLERS = {Role.OWNER.value, Role.SALES.value}
AT_THE_DESK = {Role.OWNER.value, Role.SALES.value, Role.SHOP.value}

# Everybody outside the set gets 401 (nobody logged in) or 403 (no right).
TABLE: dict[tuple[str, str], set[str]] = {
    ("GET", "api/v1/health"): EVERYBODY,
    # Only a program with a token, so no person at all.
    ("POST", "api/bridge/v1/batches"): set(),
    ("GET", "api/v1/bridge/clients"): {Role.OWNER.value},
    ("POST", "api/v1/bridge/clients"): {Role.OWNER.value},
    ("POST", "api/v1/bridge/clients/<uuid:pk>/token"): {Role.OWNER.value},
    ("DELETE", "api/v1/bridge/clients/<uuid:pk>/token"): {Role.OWNER.value},
    ("POST", "api/v1/cases"): SELLERS,
    ("POST", "api/v1/cases/search"): SELLERS,
    ("GET", "api/v1/cases/choices"): SELLERS,
    ("GET", "api/v1/cases/owners"): SELLERS,
    ("GET", "api/v1/cases/<uuid:pk>"): SELLERS,
    ("PUT", "api/v1/cases/<uuid:pk>"): SELLERS,
    ("POST", "api/v1/cases/<uuid:pk>/take"): SELLERS,
    ("PUT", "api/v1/cases/<uuid:pk>/owner"): SELLERS,
    ("PUT", "api/v1/cases/<uuid:pk>/stage"): SELLERS,
    ("PUT", "api/v1/cases/<uuid:pk>/next-step"): SELLERS,
    ("POST", "api/v1/cases/<uuid:pk>/answer"): SELLERS,
    ("GET", "api/v1/cases/views"): SELLERS,
    ("PUT", "api/v1/cases/views"): SELLERS,
    ("DELETE", "api/v1/cases/views/<uuid:pk>"): SELLERS,
    ("POST", "api/v1/cases/<uuid:pk>/close"): SELLERS,
    ("POST", "api/v1/cases/<uuid:pk>/reopen"): SELLERS,
    ("GET", "api/v1/catalog/products"): AT_THE_DESK,
    ("POST", "api/v1/catalog/products"): SELLERS,
    ("GET", "api/v1/catalog/products/<uuid:pk>"): AT_THE_DESK,
    ("PUT", "api/v1/catalog/products/<uuid:pk>"): SELLERS,
    ("POST", "api/v1/catalog/products/<uuid:pk>/prices"): SELLERS,
    ("POST", "api/v1/catalog/imports"): SELLERS,
    ("GET", "api/v1/catalog/services"): AT_THE_DESK,
    ("POST", "api/v1/catalog/services"): {Role.OWNER.value},
    ("PUT", "api/v1/catalog/services/<uuid:pk>"): {Role.OWNER.value},
    ("POST", "api/v1/catalog/services/<uuid:pk>/rates"): {Role.OWNER.value},
    ("GET", "api/v1/catalog/bundles"): AT_THE_DESK,
    ("POST", "api/v1/catalog/bundles"): SELLERS,
    ("PUT", "api/v1/catalog/bundles/<uuid:pk>"): SELLERS,
    ("GET", "api/v1/today"): SELLERS,
    ("GET", "api/v1/today/people"): {Role.OWNER.value},
    ("GET", "api/v1/today/company"): {Role.OWNER.value},
    ("GET", "api/v1/today/people/<uuid:pk>"): {Role.OWNER.value},
    ("GET", "api/v1/drafts"): SELLERS,
    ("POST", "api/v1/drafts"): SELLERS,
    ("GET", "api/v1/drafts/holders"): SELLERS,
    ("GET", "api/v1/drafts/forgotten"): {Role.OWNER.value},
    ("GET", "api/v1/drafts/reminder-hour"): SELLERS,
    ("PUT", "api/v1/drafts/reminder-hour"): SELLERS,
    ("GET", "api/v1/drafts/<uuid:pk>"): SELLERS,
    ("PUT", "api/v1/drafts/<uuid:pk>"): SELLERS,
    ("PUT", "api/v1/drafts/<uuid:pk>/holder"): SELLERS,
    ("POST", "api/v1/drafts/<uuid:pk>/finish"): SELLERS,
    ("POST", "api/v1/drafts/<uuid:pk>/reject"): SELLERS,
    ("POST", "api/v1/customers"): SELLERS,
    ("POST", "api/v1/customers/search"): SELLERS,
    ("POST", "api/v1/customers/<uuid:pk>/calls"): SELLERS,
    ("GET", "api/v1/customers/owners"): SELLERS,
    ("GET", "api/v1/customers/duplicates"): SELLERS,
    ("POST", "api/v1/customers/duplicates/<uuid:pk>/dismiss"): SELLERS,
    ("DELETE", "api/v1/customers/merges/<uuid:pk>"): SELLERS,
    ("PUT", "api/v1/customers/people/<uuid:pk>"): SELLERS,
    ("POST", "api/v1/customers/people/<uuid:pk>/consents"): SELLERS,
    ("DELETE", "api/v1/customers/consents/<uuid:pk>"): SELLERS,
    ("GET", "api/v1/customers/<uuid:pk>"): SELLERS,
    ("PUT", "api/v1/customers/<uuid:pk>"): SELLERS,
    ("PUT", "api/v1/customers/<uuid:pk>/owner"): SELLERS,
    ("POST", "api/v1/customers/<uuid:pk>/archive"): SELLERS,
    ("POST", "api/v1/customers/<uuid:pk>/people"): SELLERS,
    ("POST", "api/v1/customers/<uuid:pk>/addresses"): SELLERS,
    ("PUT", "api/v1/customers/addresses/<uuid:pk>"): SELLERS,
    ("POST", "api/v1/customers/addresses/<uuid:pk>/remove"): SELLERS,
    ("GET", "api/v1/customers/<uuid:pk>/timeline"): SELLERS,
    ("POST", "api/v1/customers/<uuid:pk>/merge"): SELLERS,
    ("POST", "api/v1/offers"): SELLERS,
    ("POST", "api/v1/offers/search"): SELLERS,
    ("GET", "api/v1/offers/<uuid:pk>"): SELLERS,
    ("PUT", "api/v1/offers/<uuid:pk>"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/preview"): SELLERS,
    ("GET", "api/v1/offers/deputies"): OWNER,
    ("POST", "api/v1/offers/deputies"): OWNER,
    ("POST", "api/v1/offers/deputies/<uuid:pk>/end"): OWNER,
    ("GET", "api/v1/offers/deputies/decisions"): OWNER,
    ("POST", "api/v1/offers/<uuid:pk>/approval"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/approval/withdraw"): SELLERS,
    # A seller may be a deputy; without it the action refuses (`test_offer_leaving.py`).
    ("POST", "api/v1/offers/<uuid:pk>/approval/approve"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/approval/send"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/approval/return"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/approval/opened"): SELLERS,
    ("PUT", "api/v1/offers/<uuid:pk>/answer-due"): SELLERS,
    ("GET", "api/v1/offers/sent-without-owner"): OWNER,
    ("POST", "api/v1/offers/<uuid:pk>/sent-without-owner"): OWNER,
    ("POST", "api/v1/offers/<uuid:pk>/sent-without-owner/seen"): OWNER,
    ("POST", "api/v1/offers/<uuid:pk>/lines"): SELLERS,
    ("PUT", "api/v1/offers/<uuid:pk>/lines"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/lines/remove"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/take"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/join"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/hand-over"): SELLERS,
    ("GET", "api/v1/offers/<uuid:pk>/comments"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/comments"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/sent"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/accept"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/reject"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/copy"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/versions"): SELLERS,
    ("GET", "api/v1/offers/<uuid:pk>/versions/<int:number>"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/versions/<int:number>/link"): SELLERS,
    ("GET", "api/v1/offers/<uuid:pk>/versions/<int:number>/pdf"): SELLERS,
    ("GET", "api/v1/offers/<uuid:pk>/versions/<int:number>/mail"): SELLERS,
    ("POST", "api/v1/offers/<uuid:pk>/versions/<int:number>/mail"): SELLERS,
    # Whoever has the token. `tests/security/test_offer_link.py` checks the rest.
    ("GET", "api/public/v1/offer"): EVERYBODY,
    ("GET", "api/v1/offers/<uuid:pk>/versions/<int:number>/draft-pdf"): SELLERS,
    ("GET", "api/v1/auth/session"): EVERYBODY,
    ("POST", "api/v1/auth/login"): EVERYBODY,
    ("POST", "api/v1/auth/logout"): EVERYBODY,
    ("POST", "api/v1/auth/second-factor/totp"): KNOWN_PERSON,
    ("POST", "api/v1/auth/second-factor/recovery-code"): KNOWN_PERSON,
    ("POST", "api/v1/auth/second-factor/passkey/options"): KNOWN_PERSON,
    ("POST", "api/v1/auth/second-factor/passkey"): KNOWN_PERSON,
    ("POST", "api/v1/auth/enrollment/totp"): KNOWN_PERSON,
    ("POST", "api/v1/auth/enrollment/totp/confirm"): KNOWN_PERSON,
    ("GET", "api/v1/auth/me"): LOGGED_IN,
    ("POST", "api/v1/auth/password"): LOGGED_IN,
    ("POST", "api/v1/auth/recovery-codes"): LOGGED_IN,
    ("POST", "api/v1/auth/second-factor/reset"): LOGGED_IN,
    ("GET", "api/v1/auth/passkeys"): LOGGED_IN,
    ("POST", "api/v1/auth/passkeys"): LOGGED_IN,
    ("POST", "api/v1/auth/passkeys/options"): LOGGED_IN,
    ("DELETE", "api/v1/auth/passkeys/<uuid:pk>"): LOGGED_IN,
    ("POST", "api/v1/feedback"): LOGGED_IN,
    ("POST", "api/v1/files"): AT_THE_DESK,
    ("GET", "api/v1/files/<uuid:pk>"): AT_THE_DESK,
    ("GET", "api/v1/me/preferences"): LOGGED_IN,
    ("PUT", "api/v1/me/preferences"): LOGGED_IN,
    ("GET", "api/v1/menu"): LOGGED_IN,
    ("GET", "api/v1/notifications"): LOGGED_IN,
    ("POST", "api/v1/notifications/read"): LOGGED_IN,
    ("POST", "api/v1/command/parse"): AT_THE_DESK,
    ("POST", "api/v1/search"): AT_THE_DESK,
    ("POST", "api/v1/tasks"): SELLERS,
    ("GET", "api/v1/tasks/mine"): SELLERS,
    ("PUT", "api/v1/tasks/<uuid:pk>"): SELLERS,
    ("DELETE", "api/v1/tasks/<uuid:pk>"): SELLERS,
    ("POST", "api/v1/tasks/<uuid:pk>/done"): SELLERS,
    ("GET", "api/v1/tasks/cases/<uuid:pk>"): SELLERS,
    ("GET", "api/v1/tasks/cases/<uuid:pk>/comments"): SELLERS,
    ("POST", "api/v1/tasks/cases/<uuid:pk>/comments"): SELLERS,
    ("POST", "api/v1/promises"): SELLERS,
    ("POST", "api/v1/promises/<uuid:pk>/kept"): SELLERS,
}


# Body and its type; the wrong type is refused before anybody asks who sends it.
JSON = ("{}", "application/json")
BODIES = {"api/v1/files": ("--x--", "multipart/form-data; boundary=x")}


def endpoints(resolver: URLResolver, prefix: str = "") -> Iterator[tuple[str, str]]:
    for entry in resolver.url_patterns:
        route = f"{prefix}{entry.pattern}"
        if isinstance(entry, URLResolver):
            yield from endpoints(entry, route)
        else:
            yield from ((method, route) for method in methods(entry))


def methods(entry: URLPattern) -> list[str]:
    view = getattr(entry.callback, "cls", None)
    names = ("get", "post", "put", "patch", "delete", "head", "trace")
    return [name.upper() for name in names if hasattr(view, name)]


def test_every_endpoint_has_a_row_and_every_row_an_endpoint() -> None:
    assert set(endpoints(get_resolver())) == set(TABLE)


def browser_of(persona: str) -> tuple[Browser, StaffUser]:
    user = staff(role=Role.SALES if persona in {ANONYMOUS, HALF_WAY} else Role(persona))
    phone, _ = enrolled_phone(user)
    browser = Browser()
    if persona == HALF_WAY:
        browser.give_password(user)
    elif persona != ANONYMOUS:
        browser.log_in(user, phone)
    return browser, user


@pytest.mark.django_db
@pytest.mark.parametrize("persona", sorted(EVERYBODY))
@pytest.mark.parametrize(("method", "route"), TABLE)
def test_only_the_people_from_the_table_get_an_answer(
    method: str, route: str, persona: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    register_file_owner(monkeypatch, view=FILES_USE)
    modules.register(BRIDGE)
    modules.register(CATALOG)
    modules.register(CASES)
    modules.register(TASKS)
    modules.register(CAPTURE)
    modules.register(TODAY)
    modules.register(OFFERS)
    with time_machine.travel(NOW, tick=False):
        browser, user = browser_of(persona)
        passkey = Passkey.objects.create(
            user=user,
            name="x",
            credential_id=KEY.credential_id,
            credential_data=KEY.credential_data(),
            created_at=NOW,
        )
        # The same identifier, so one address leads to each of them.
        StoredFile.objects.create(
            pk=passkey.pk,
            owner_kind=OWNER_KIND,
            owner_id=customer_of(user).pk,
            name="umowa.pdf",
            media_type="application/pdf",
            size=1,
            sha256="ab" * 32,
            data_class=DataClass.CONFIDENTIAL,
            added_by=user,
            added_at=NOW,
        )
        BridgeClient.objects.create(pk=passkey.pk, name="Serwer", created_at=NOW)
        customer_with_everything(user, passkey.pk)
        catalog_with_everything(passkey.pk)
        case_with_everything(user, passkey.pk)
        work_with_everything(user, passkey.pk)
        draft_with_everything(user, passkey.pk)
        StaffUser.objects.create(pk=passkey.pk, email="dzien@example.test", role=Role.OWNER)
        offer_with_everything(user, passkey.pk)
        monkeypatch.setattr(MemoryStorage, "shared", {"ab" * 32: b"x"})
        address = "/" + route.replace("<uuid:pk>", str(passkey.pk)).replace("<int:number>", "1")
        token = browser.cookies["csrftoken"].value
        response = browser.generic(
            method, address, *BODIES.get(route, JSON), headers={"X-CSRFToken": token}
        )

    is_unknown = persona in {ANONYMOUS, HALF_WAY} or route in MACHINE_ENDPOINTS
    refusal = 401 if is_unknown else 403
    if persona in TABLE[method, route]:
        assert response.status_code not in {401, 403, 404, 405}
        assert response.status_code < 500
    else:
        assert response.status_code == refusal
