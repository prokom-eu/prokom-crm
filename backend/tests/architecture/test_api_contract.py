"""KA8: shared/openapi.yaml describes the real API, and a change of the API is visible in it."""

from pathlib import Path

from django.core.management import call_command
from django.urls import include, path
from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

CONTRACT = Path(__file__).resolve().parents[3] / "shared" / "openapi.yaml"


class AddedView(APIView):
    @extend_schema(operation_id="added", responses={204: None})
    def get(self, _request: Request) -> Response:
        return Response(status=204)


urlpatterns = [
    path("", include("config.urls")),
    path("api/v1/added", AddedView.as_view(), name="added"),
]


def generated_contract(directory: Path, *, urlconf: str = "config.urls") -> str:
    file = directory / "openapi.yaml"
    call_command("spectacular", file=str(file), urlconf=urlconf, validate=True, fail_on_warn=True)
    return file.read_text(encoding="utf-8")


def test_contract_in_the_repository_matches_the_backend(tmp_path: Path) -> None:
    assert CONTRACT.read_text(encoding="utf-8") == generated_contract(tmp_path)


def test_new_endpoint_changes_the_contract(tmp_path: Path) -> None:
    contract = generated_contract(tmp_path, urlconf=__name__)

    assert "/api/v1/added:" in contract
    assert contract != CONTRACT.read_text(encoding="utf-8")
