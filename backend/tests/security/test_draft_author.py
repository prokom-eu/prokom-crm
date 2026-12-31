"""A draft waits on a shared computer and must not land on the account of the next person."""

import pytest

from apps.capture.models import Draft
from core.auth.tests.panel import Panel
from tests.company import seller

pytestmark = pytest.mark.django_db
OLA = "ola@example.test"


def test_draft_of_one_person_is_refused_in_the_session_of_another() -> None:
    anna, ola = seller(), seller(email=OLA)

    refused = Panel(ola, "/api/v1/drafts").ask(
        "post", "", {"text": "Hotel chce kamery", "author_id": str(anna.pk)}
    )

    assert refused.status_code == 409
    assert refused.json()["code"] == "draft_of_other_person"
    assert not Draft.objects.exists()


def test_own_draft_is_saved() -> None:
    anna = seller()

    saved = Panel(anna, "/api/v1/drafts").ask(
        "post", "", {"text": "Hotel chce kamery", "author_id": str(anna.pk)}
    )

    assert saved.status_code == 201
    assert Draft.objects.get().author == anna
