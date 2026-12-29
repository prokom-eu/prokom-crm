"""The door for the program in the company (docs/08 §2). It lets batches in and nothing out."""

import re

from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bridge.api.problems import BatchTooLargeError
from apps.bridge.api.serializers import BatchSerializer, ReceivedBatchSerializer
from apps.bridge.application.dto import SentBatch
from apps.bridge.application.receiving import client_with, note_refusal, receive
from apps.bridge.domain.batches import InvalidBatchError
from apps.bridge.permissions import BRIDGE_DELIVER
from core.actions.application.context import Context
from core.api.machines import Machine, MachineOnly, MachineToken, machine_of
from core.auth.api.base import clock, data_of, documented

# The program stops at 900 kB; a little more, so the limit here never splits what it has packed.
LARGEST_BODY = 1_000_000
_PROGRAM = re.compile(r"prokom-agent/([0-9.]{1,20})")


class ComputerToken(MachineToken):
    def machine_with(self, token: str) -> Machine | None:
        client_id, lets_in = client_with(token)
        if client_id is not None and lets_in:
            return Machine(client_id)
        note_refusal(_program(), client_id=client_id)
        return None


class BatchesView(APIView):
    authentication_classes = (ComputerToken,)
    permission_classes = (MachineOnly,)

    @documented(
        "bridge_batch_send",
        ReceivedBatchSerializer,
        body=BatchSerializer,
        problems=(400, 401, 404, 409, 413),
        status=201,
    )
    def post(self, request: Request) -> Response:
        # why: before `request.data`, which reads the whole body into memory.
        length = request.META.get("CONTENT_LENGTH") or ""
        if length.isdecimal() and int(length) > LARGEST_BODY:
            raise BatchTooLargeError
        client_id = machine_of(request).id
        sent = _batch_from(request)
        receive(
            # why: with the computer, because the number is given outside and may repeat elsewhere.
            _program(f"{client_id}:{sent.number}"),
            client_id=client_id,
            sent=sent,
            program_version=_version_of(request),
        )
        return Response(ReceivedBatchSerializer({"id": sent.number}).data, status=201)


def _program(key: str = "") -> Context:
    return Context.for_service(
        "bridge.batches", granted={BRIDGE_DELIVER}, clock=clock, idempotency_key=key
    )


def _batch_from(request: Request) -> SentBatch:
    try:
        given = data_of(request, BatchSerializer)
    except ValidationError as error:
        # why: the program reads only a short answer, and a list of mistakes has no end.
        raise InvalidBatchError from error
    return SentBatch(
        number=given["id"],
        kind=given["kind"],
        format_version=given["format_version"],
        read_at=given["read_at"],
        rows=given["records"],
    )


def _version_of(request: Request) -> str:
    program = _PROGRAM.fullmatch(request.headers.get("User-Agent", ""))
    return program[1] if program else ""
