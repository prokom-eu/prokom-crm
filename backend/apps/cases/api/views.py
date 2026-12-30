"""Cases: the board and the list, one case, and its data."""

from typing import Any
from uuid import UUID

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cases.api.incoming import (
    CaseSearchSerializer,
    ChangedCaseSerializer,
    NewCaseSerializer,
)
from apps.cases.api.outgoing import (
    CaseChoicesSerializer,
    CaseOwnersSerializer,
    CasePageSerializer,
    CaseSerializer,
)
from apps.cases.application.commands import create_case, edit_case
from apps.cases.application.dto import CaseData, CaseFilters, NextStep
from apps.cases.application.queries import (
    case_card,
    case_list,
    possible_owners,
    processes,
    reasons,
)
from apps.cases.permissions import CASES_EDIT, CASES_VIEW
from core.actions.api.context import context_of
from core.api.serializers import AddedSerializer
from core.auth.api.base import data_of, documented, own_account
from core.domain.money import Money
from core.permissions.api.permissions import RequirePermission
from core.permissions.application.access import require_permission


class CasesView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CASES_EDIT

    @documented(
        "case_add",
        AddedSerializer,
        body=NewCaseSerializer,
        problems=(400, 401, 404, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request) -> Response:
        given = data_of(request, NewCaseSerializer)
        step = given.get("next_step")
        added = create_case(
            context_of(request),
            line=given["line"],
            kind=given["kind"],
            case=_case_of(given["case"]),
            owner_id=given.get("owner_id"),
            next_step=NextStep(**step) if step else None,
            reported_at=given.get("reported_at"),
        )
        return Response(AddedSerializer({"id": added}).data, status=201)


class CaseSearchView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CASES_VIEW

    # why: sent in the body, because an address of a page stays in logs and in the history of the
    # browser, and people look for a name.
    @documented(
        "case_search", CasePageSerializer, body=CaseSearchSerializer, problems=(400, 401, 404)
    )
    def post(self, request: Request) -> Response:
        given = data_of(request, CaseSearchSerializer)
        after = given.pop("after", None)
        found = case_list(own_account(request), CaseFilters(**given), after=after)
        return Response(CasePageSerializer(found).data)


class CaseChoicesView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CASES_VIEW

    @documented("case_choices", CaseChoicesSerializer, problems=(401, 403, 404))
    def get(self, request: Request) -> Response:
        user = own_account(request)
        choices = {"processes": processes(user), "reasons": reasons(user)}
        return Response(CaseChoicesSerializer(choices).data)


class CaseOwnersView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CASES_VIEW

    @documented("case_possible_owners", CaseOwnersSerializer, problems=(401, 403, 404))
    def get(self, request: Request) -> Response:
        owners = possible_owners(own_account(request))
        return Response(CaseOwnersSerializer({"owners": owners}).data)


class CaseView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CASES_VIEW

    @documented("case", CaseSerializer, problems=(401, 403, 404))
    def get(self, request: Request, pk: UUID) -> Response:
        return Response(CaseSerializer(case_card(own_account(request), pk)).data)

    @documented(
        "case_edit", None, body=ChangedCaseSerializer, problems=(400, 401, 404, 409), status=204
    )
    def put(self, request: Request, pk: UUID) -> Response:
        """Everything that people write, also what stays the same, except the customer."""
        # why: the answer to a person without the right is a refusal, not mistakes in the form.
        require_permission(own_account(request), CASES_EDIT)
        given = data_of(request, ChangedCaseSerializer)
        edit_case(
            context_of(request), case_id=pk, version=given["version"], case=_case_of(given["case"])
        )
        return Response(status=204)


def _case_of(given: dict[str, Any]) -> CaseData:
    written = dict(given)
    net = written.pop("estimated_net", None)
    return CaseData(
        **written,
        estimated=None if net is None else Money(net),
        keeps_customer="customer_id" not in given,
    )
