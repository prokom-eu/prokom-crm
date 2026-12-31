"""Tasks, promises and comments: the list of one person and the card of a case."""

from typing import Any
from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.tasks.api.serializers import (
    BeforeSerializer,
    CaseWorkSerializer,
    ChangedTaskSerializer,
    CommentPageSerializer,
    MyWorkSerializer,
    NewCommentSerializer,
    NewPromiseSerializer,
    NewTaskSerializer,
)
from apps.tasks.application.commands import (
    add_comment,
    add_task,
    change_task,
    finish_task,
    give_promise,
    keep_promise,
    withdraw_task,
)
from apps.tasks.application.dto import CASE, CUSTOMER, PromiseData, TaskData
from apps.tasks.application.queries import case_comments, case_work, my_work
from apps.tasks.permissions import TASKS_EDIT, TASKS_VIEW
from core.actions.api.context import context_of
from core.api.serializers import AddedSerializer
from core.auth.api.base import clock, data_of, documented, own_account
from core.auth.api.serializers import EmptySerializer
from core.domain.ids import ObjectRef
from core.permissions.api.permissions import RequirePermission

_PROBLEMS = (400, 401, 404, 409)


class MyWorkView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = TASKS_VIEW

    @documented("my_work", MyWorkSerializer, problems=(401, 403, 404))
    def get(self, request: Request) -> Response:
        work = my_work(own_account(request), now=clock.now())
        return Response(MyWorkSerializer(work).data)


class CaseWorkView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = TASKS_VIEW

    @documented("case_work", CaseWorkSerializer, problems=(401, 403, 404))
    def get(self, request: Request, pk: UUID) -> Response:
        return Response(CaseWorkSerializer(case_work(own_account(request), pk)).data)


class TasksView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = TASKS_EDIT

    @documented(
        "task_add",
        AddedSerializer,
        body=NewTaskSerializer,
        problems=_PROBLEMS,
        status=201,
        with_key=True,
    )
    def post(self, request: Request) -> Response:
        given = data_of(request, NewTaskSerializer)
        task = TaskData(**given["task"])
        added = add_task(context_of(request), task=task, about=_about(given.get("about")))
        return Response(AddedSerializer({"id": added}).data, status=201)


class TaskView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = TASKS_EDIT

    @documented("task_change", None, body=ChangedTaskSerializer, problems=_PROBLEMS, status=204)
    def put(self, request: Request, pk: UUID) -> Response:
        given = data_of(request, ChangedTaskSerializer)
        task = TaskData(**given["task"])
        change_task(context_of(request), task_id=pk, version=given["version"], task=task)
        return Response(status=204)

    @documented("task_withdraw", None, problems=(401, 403, 404, 409), status=204)
    def delete(self, request: Request, pk: UUID) -> Response:
        withdraw_task(context_of(request), task_id=pk)
        return Response(status=204)


class TaskDoneView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = TASKS_EDIT

    @documented("task_finish", None, body=EmptySerializer, problems=_PROBLEMS, status=204)
    def post(self, request: Request, pk: UUID) -> Response:
        data_of(request)
        finish_task(context_of(request), task_id=pk)
        return Response(status=204)


class PromisesView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = TASKS_EDIT

    @documented(
        "promise_give",
        AddedSerializer,
        body=NewPromiseSerializer,
        problems=_PROBLEMS,
        status=201,
        with_key=True,
    )
    def post(self, request: Request) -> Response:
        given = data_of(request, NewPromiseSerializer)
        about = given["about"]
        promise = PromiseData(**given["promise"])
        added = give_promise(context_of(request), promise=promise, about=_subject(about))
        return Response(AddedSerializer({"id": added}).data, status=201)


class PromiseKeptView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = TASKS_EDIT

    @documented("promise_keep", None, body=EmptySerializer, problems=_PROBLEMS, status=204)
    def post(self, request: Request, pk: UUID) -> Response:
        data_of(request)
        keep_promise(context_of(request), promise_id=pk)
        return Response(status=204)


class CaseCommentsView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = TASKS_VIEW

    @extend_schema(parameters=[BeforeSerializer])
    @documented("case_comments", CommentPageSerializer, problems=(400, 401, 403, 404))
    def get(self, request: Request, pk: UUID) -> Response:
        asked = BeforeSerializer(data=request.query_params.dict())
        asked.is_valid(raise_exception=True)
        page = case_comments(own_account(request), pk, **asked.validated_data)
        return Response(CommentPageSerializer(page).data)

    @documented(
        "comment_add",
        AddedSerializer,
        body=NewCommentSerializer,
        problems=_PROBLEMS,
        status=201,
        with_key=True,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        given = data_of(request, NewCommentSerializer)
        added = add_comment(context_of(request), case_id=pk, **given)
        return Response(AddedSerializer({"id": added}).data, status=201)


def _about(given: dict[str, Any] | None) -> ObjectRef | None:
    return _subject(given) if given else None


def _subject(given: dict[str, Any]) -> ObjectRef:
    """The serializer has checked that there is exactly one."""
    if case_id := given.get("case_id"):
        return ObjectRef(CASE, case_id)
    return ObjectRef(CUSTOMER, given["customer_id"])
