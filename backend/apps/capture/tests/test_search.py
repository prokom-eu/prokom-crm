"""What the bar finds about drafts (docs/22, step 1.10, KA 1)."""

import pytest

from apps.capture.application.commands import reject_draft
from apps.capture.application.dto import DraftData
from apps.capture.tests.builders import draft_of
from core.search.application.queries import search
from tests.company import as_, seller

pytestmark = pytest.mark.django_db


def test_draft_is_found_by_its_text_and_says_who_finishes_it() -> None:
    anna = seller()
    draft = draft_of(anna, DraftData(text="Pan z pensjonatu chce kamery " + "bardzo " * 50))

    [hit] = search(anna, "pensjonat")

    assert (hit.record.kind, hit.record.id) == ("draft", draft.pk)
    assert hit.detail == anna.full_name
    assert len(hit.title) == 120


@pytest.mark.parametrize(
    "draft",
    [DraftData(text="Kamery", phone="600 333 444"), DraftData(text="Kamery, tel. 600-333-444")],
)
def test_draft_is_found_by_the_phone_however_it_was_typed(draft: DraftData) -> None:
    anna = seller()
    draft_of(anna, draft)
    draft_of(anna, DraftData(text="Rolki", phone="600 000 001"))

    assert [hit.title for hit in search(anna, "600333444")] == [draft.text]


def test_closed_draft_is_not_found() -> None:
    anna = seller()
    draft = draft_of(anna)
    reject_draft(as_(anna), draft_id=draft.pk, version=1, reason="Pomyłka")

    assert search(anna, "pensjonat") == []
