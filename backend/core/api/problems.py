"""Every refusal and error of the API in one format: Problem Details (docs/03 §6)."""

from collections.abc import Collection, Iterable
from dataclasses import dataclass
from typing import Any

import structlog
from django.core.exceptions import PermissionDenied
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import APIException, NotAuthenticated, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from core.domain.errors import DomainError

logger = structlog.get_logger(__name__)


@dataclass(frozen=True, slots=True)
class ProblemType:
    status: int
    title: str
    # Only these details of the error leave the server.
    public_details: Collection[str] = ()


_UNKNOWN = ProblemType(status.HTTP_400_BAD_REQUEST, "Nie można wykonać tej czynności.")
_types: dict[str, ProblemType] = {}


def register_problem(error: type[DomainError], problem: ProblemType) -> None:
    """An app says how its error looks from outside. An unregistered one shows only its code."""
    _types[error.code] = problem


def exception_handler(error: Exception, context: dict[str, Any]) -> Response | None:
    response = (
        _domain_problem(error)
        if isinstance(error, DomainError)
        else _framework_problem(error, context)
    )
    if response is not None and response.status_code == status.HTTP_403_FORBIDDEN:
        _log_refusal(response, context)
    return response


def _domain_problem(error: DomainError) -> Response:
    problem = _types.get(error.code, _UNKNOWN)
    details = {name: error.details[name] for name in problem.public_details}
    response = _response(problem.status, error.code, problem.title, **details)
    if "retry_after" in details:
        response["Retry-After"] = str(details["retry_after"])
    return response


def _framework_problem(error: Exception, context: dict[str, Any]) -> Response | None:
    answer = drf_exception_handler(error, context)
    if answer is None:
        return None
    if isinstance(error, ValidationError):
        problem = _response(
            answer.status_code, "invalid", "Popraw zaznaczone pola.", errors=_by_field(answer.data)
        )
    else:
        problem = _response(answer.status_code, _code_of(error), _title_of(error, answer))
    for name in ("WWW-Authenticate", "Retry-After"):
        if name in answer:
            problem[name] = answer[name]
    return problem


def _by_field(found: Any, path: str = "") -> dict[str, list[str]]:
    """One list of texts for each field, as the contract promises: `card.lines.0`, not a tree."""
    nested: Iterable[tuple[object, Any]]
    if isinstance(found, str):
        found = [found]
    if isinstance(found, dict):
        nested = found.items()
    elif any(isinstance(one, dict | list) for one in found):
        nested = enumerate(found)
    else:
        return {path or "non_field_errors": [str(one) for one in found]}
    return {
        field: texts
        for name, below in nested
        for field, texts in _by_field(below, f"{path}.{name}" if path else str(name)).items()
        if texts
    }


def _title_of(error: Exception, answer: Response) -> str:
    # why: the text given to errors of Django is meant for logs and may hold data of the record.
    if isinstance(error, Http404):
        return "Nie ma takiej strony."
    if isinstance(error, PermissionDenied):
        return "Brak dostępu."
    return str(answer.data["detail"])


def _code_of(error: Exception) -> str:
    if isinstance(error, NotAuthenticated):
        return "not_authenticated"
    if isinstance(error, Http404):
        return "not_found"
    if isinstance(error, PermissionDenied):
        return "permission_denied"
    return error.default_code if isinstance(error, APIException) else "error"


def _response(status_code: int, code: str, title: str, **extra: object) -> Response:
    body = {
        "type": f"urn:prokom:problem:{code}",
        "title": title,
        "status": status_code,
        "code": code,
        **extra,
    }
    return Response(body, status=status_code, content_type="application/problem+json")


def _log_refusal(response: Response, context: dict[str, Any]) -> None:
    request = context["request"]
    match = request.resolver_match
    logger.warning(
        "request_refused",
        code=response.data["code"],
        method=request.method,
        # why: the pattern, not the address, because an address may hold personal data.
        route=match.route if match else None,
        user=str(getattr(getattr(request, "_user", None), "pk", None)),
    )
