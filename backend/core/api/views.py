from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.api.serializers import HealthSerializer


class HealthView(APIView):
    """Liveness probe for monitoring and deploys. Public, so it says nothing but "ok"."""

    @extend_schema(operation_id="health", responses=HealthSerializer)
    def get(self, _request: Request) -> Response:
        return Response({"status": "ok"})
