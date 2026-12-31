"""The screen of the day: of the person, and for the owner of the system of anybody."""

from uuid import UUID

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.today.api.serializers import DaySerializer, PeopleOfDaySerializer
from apps.today.application.queries import day_of, day_of_company, my_day, people_of_the_day
from apps.today.permissions import TODAY_OVERSEE, TODAY_VIEW
from core.auth.api.base import clock, documented, own_account
from core.permissions.api.permissions import RequirePermission

_PROBLEMS = (401, 403, 404)


class MyDayView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = TODAY_VIEW

    @documented("my_day", DaySerializer, problems=_PROBLEMS)
    def get(self, request: Request) -> Response:
        return Response(DaySerializer(my_day(own_account(request), now=clock.now())).data)


class CompanyDayView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = TODAY_OVERSEE

    @documented("company_day", DaySerializer, problems=_PROBLEMS)
    def get(self, request: Request) -> Response:
        return Response(DaySerializer(day_of_company(own_account(request), now=clock.now())).data)


class PeopleOfDayView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = TODAY_OVERSEE

    @documented("people_of_day", PeopleOfDaySerializer, problems=_PROBLEMS)
    def get(self, request: Request) -> Response:
        people = {"people": people_of_the_day(own_account(request))}
        return Response(PeopleOfDaySerializer(people).data)


class DayOfPersonView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = TODAY_OVERSEE

    @documented("day_of_person", DaySerializer, problems=_PROBLEMS)
    def get(self, request: Request, pk: UUID) -> Response:
        return Response(DaySerializer(day_of(own_account(request), pk, now=clock.now())).data)
