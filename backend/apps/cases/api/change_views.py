"""One view for each thing that happens to a case."""

from uuid import UUID

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cases.api.incoming import (
    AnswerSerializer,
    CaseOwnerSerializer,
    ChangedNextStepSerializer,
    ChangedStageSerializer,
    ClosingSerializer,
    ReopeningSerializer,
)
from apps.cases.application.commands import (
    assign_case,
    change_stage,
    close_case,
    note_answer,
    reopen_case,
    set_next_step,
    take_case,
)
from apps.cases.application.dto import NextStep
from apps.cases.permissions import CASES_EDIT
from core.actions.api.context import context_of
from core.auth.api.base import data_of, documented
from core.auth.api.serializers import EmptySerializer
from core.permissions.api.permissions import RequirePermission

_PROBLEMS = (400, 401, 404, 409)


class CaseTakingView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CASES_EDIT

    @documented("case_take", None, body=EmptySerializer, problems=_PROBLEMS, status=204)
    def post(self, request: Request, pk: UUID) -> Response:
        data_of(request)
        take_case(context_of(request), case_id=pk)
        return Response(status=204)


class CaseOwnerView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CASES_EDIT

    @documented("case_assign", None, body=CaseOwnerSerializer, problems=_PROBLEMS, status=204)
    def put(self, request: Request, pk: UUID) -> Response:
        given = data_of(request, CaseOwnerSerializer)
        assign_case(context_of(request), case_id=pk, **given)
        return Response(status=204)


class CaseStageView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CASES_EDIT

    @documented(
        "case_change_stage", None, body=ChangedStageSerializer, problems=_PROBLEMS, status=204
    )
    def put(self, request: Request, pk: UUID) -> Response:
        given = data_of(request, ChangedStageSerializer)
        confirmed = frozenset(given.pop("confirmed", ()))
        change_stage(context_of(request), case_id=pk, confirmed=confirmed, **given)
        return Response(status=204)


class CaseNextStepView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CASES_EDIT

    @documented(
        "case_set_next_step", None, body=ChangedNextStepSerializer, problems=_PROBLEMS, status=204
    )
    def put(self, request: Request, pk: UUID) -> Response:
        given = data_of(request, ChangedNextStepSerializer)
        step = NextStep(**given["next_step"])
        set_next_step(context_of(request), case_id=pk, version=given["version"], next_step=step)
        return Response(status=204)


class CaseAnswerView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CASES_EDIT

    @documented("case_note_answer", None, body=AnswerSerializer, problems=_PROBLEMS, status=204)
    def post(self, request: Request, pk: UUID) -> Response:
        note_answer(context_of(request), case_id=pk, **data_of(request, AnswerSerializer))
        return Response(status=204)


class CaseClosingView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CASES_EDIT

    @documented("case_close", None, body=ClosingSerializer, problems=_PROBLEMS, status=204)
    def post(self, request: Request, pk: UUID) -> Response:
        close_case(context_of(request), case_id=pk, **data_of(request, ClosingSerializer))
        return Response(status=204)


class CaseReopeningView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CASES_EDIT

    @documented("case_reopen", None, body=ReopeningSerializer, problems=_PROBLEMS, status=204)
    def post(self, request: Request, pk: UUID) -> Response:
        given = data_of(request, ReopeningSerializer)
        step = NextStep(**given.pop("next_step"))
        reopen_case(context_of(request), case_id=pk, next_step=step, **given)
        return Response(status=204)
