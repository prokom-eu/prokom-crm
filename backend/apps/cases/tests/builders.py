"""Cases for tests. Customers and people are made up."""

from dataclasses import replace
from datetime import datetime, timedelta
from importlib import import_module
from typing import Any
from uuid import UUID

from django.apps import apps

from apps.cases.application.commands import close_case, create_case
from apps.cases.application.dto import CaseData, NextStep
from apps.cases.domain.progress import CaseKind, CaseState, Outcome
from apps.cases.models import Case, OutcomeReason, Pipeline, SavedView, Stage
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from core.calendar.clock import FixedClock
from core.domain.lines import BusinessLine
from tests.company import as_, boss

ASKED = CaseData(title="Kamery w pensjonacie")
CALL = NextStep("Zadzwoń w sprawie terminu", NOW + timedelta(days=1))


def start_data() -> None:
    """Tests with real transactions empty every table, also what a migration has put there."""
    if not Pipeline.objects.exists():
        put_start_data()


def put_start_data() -> None:
    """Exactly what the migration does, so an empty migration breaks the tests."""
    for operation in import_module("apps.cases.migrations.0002_start_data").Migration.operations:
        operation.code(apps, None)


def new_case(line: BusinessLine = BusinessLine.BUSINESS, **data: Any) -> Case:
    """Nobody has taken it yet."""
    start_data()
    added: UUID = create_case(
        as_(boss()), line=line, kind=CaseKind.SALE, case=replace(ASKED, **data)
    )
    return Case.objects.get(pk=added)


def led_by(owner: StaffUser, line: BusinessLine = BusinessLine.BUSINESS, **data: Any) -> Case:
    start_data()
    added: UUID = create_case(
        as_(boss()),
        line=line,
        kind=CaseKind.SALE,
        case=replace(ASKED, **data),
        owner_id=owner.pk,
        next_step=CALL,
    )
    return Case.objects.get(pk=added)


def forgotten() -> Case:
    """The promised time of the answer has come."""
    case = new_case()
    Case.objects.filter(pk=case.pk).update(answer_by=NOW)
    return case


def new_fault(**data: Any) -> Case:
    """Something does not work. Its stages are not decided yet, so a test needs its own."""
    line, kind = BusinessLine.BUSINESS, CaseKind.REQUEST
    pipeline = Pipeline.objects.create(line=line, kind=kind, name="Zgłoszenia")
    Stage.objects.create(pipeline=pipeline, position=1, name="nowe")
    added: UUID = create_case(as_(boss()), line=line, kind=kind, case=replace(ASKED, **data))
    return Case.objects.get(pk=added)


def stage(name: str, line: BusinessLine = BusinessLine.BUSINESS) -> Stage:
    return Stage.objects.get(name=name, pipeline__line=line)


def reason(outcome: Outcome = Outcome.LOST) -> OutcomeReason:
    return OutcomeReason.objects.filter(outcome=outcome).order_by("pk")[0]


def won(owner: StaffUser) -> Case:
    return closed(owner, Outcome.WON)


def closed(owner: StaffUser, outcome: Outcome = Outcome.LOST) -> Case:
    case = led_by(owner)
    close_case(
        as_(boss()), case_id=case.pk, version=1, outcome=outcome, reason_id=reason(outcome).pk
    )
    case.refresh_from_db()
    return case


def case_with_everything(user: StaffUser, pk: UUID) -> None:
    """Under this identifier, and led by this person, so every address leads to it."""
    start_data()
    Case.objects.create(
        pk=pk,
        number="S/2027/99999",
        line=BusinessLine.BUSINESS,
        kind=CaseKind.SALE,
        stage=stage("zapytanie"),
        title="Kamery",
        source="PHONE",
        owner=user,
        next_step=CALL.text,
        next_step_at=CALL.at,
        reported_at=NOW,
        answer_by=NOW,
        created_at=NOW,
    )
    SavedView.objects.create(
        pk=pk, user=user, name="Moje", layout="list", whose="MINE", state=CaseState.OPEN
    )


def at(moment: datetime, user: StaffUser) -> Context:
    return replace(as_(user), clock=FixedClock(moment))
