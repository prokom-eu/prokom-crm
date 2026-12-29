"""What the four lines start with (docs/06 §2). Without it nobody can add a case."""

import pytest
from django.db import IntegrityError, transaction

from apps.cases.models import OutcomeReason, Pipeline, Stage, StageGate
from apps.cases.tests.builders import put_start_data
from core.domain.lines import BusinessLine

pytestmark = pytest.mark.django_db
EXPECTED: dict[str, list[tuple[str, set[str]]]] = {
    "BIZNES": [
        ("zapytanie", set()),
        ("kwalifikacja", set()),
        ("oferta", {"HAS_NIP", "HAS_NEED"}),
        ("negocjacje", set()),
        ("wdrożenie", {"HAS_ACCEPTED_OFFER", "HAS_AGREED_DATE"}),
        ("opieka", set()),
    ],
    "INSTALACJE": [
        ("zapytanie", set()),
        ("wizja lokalna", set()),
        ("oferta", {"HAS_SITE_PHOTOS", "HAS_SITE_NOTE"}),
        ("negocjacje", set()),
        ("montaż", set()),
        ("odbiór", {"HAS_SIGNED_PROTOCOL"}),
        ("serwis", set()),
    ],
    "SOFTWARE": [
        ("zapytanie", set()),
        ("rozmowa", set()),
        ("wycena", {"HAS_WRITTEN_SCOPE"}),
        ("projekt", {"HAS_ACCEPTED_OFFER", "HAS_DEPOSIT"}),
        ("wdrożenie", set()),
        ("utrzymanie", set()),
    ],
    "SKLEPY": [
        ("zapytanie", set()),
        ("oferta", set()),
        ("zamówienie", {"HAS_ACCEPTED_OFFER"}),
        ("odbiór", set()),
    ],
}


@pytest.fixture(autouse=True)
def _only_what_the_migration_puts() -> None:
    for model in (StageGate, Stage, Pipeline, OutcomeReason):
        model.objects.all().delete()
    put_start_data()


def test_stages_and_gates_are_those_from_the_documentation() -> None:
    saved = {
        pipeline.line: [
            (stage.name, {gate.rule for gate in stage.gates.all()})
            for stage in pipeline.stages.order_by("position")
        ]
        for pipeline in Pipeline.objects.filter(kind="SALE")
    }

    assert saved == EXPECTED
    assert saved.keys() == {line.value for line in BusinessLine}


def test_only_the_last_stage_is_final() -> None:
    last = {steps[-1][0] for steps in EXPECTED.values()}

    final = Stage.objects.filter(is_final=True)

    assert {one.name for one in final} == last
    assert final.count() == len(EXPECTED)


def test_every_outcome_has_reasons() -> None:
    assert {*OutcomeReason.objects.values_list("outcome", flat=True)} == {
        "WON",
        "LOST",
        "CANCELLED",
    }


def test_line_has_one_process_of_a_kind() -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        Pipeline.objects.create(line="BIZNES", kind="SALE", name="drugi")
