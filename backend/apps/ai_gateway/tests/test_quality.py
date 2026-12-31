"""How many of the twenty made-up mails are read well (KA of docs/10 §5, point 6)."""

from collections.abc import Mapping
from dataclasses import replace

import pytest

from apps.ai_gateway.application.quality import Miss, examples, quality_of
from apps.ai_gateway.models import AiCall
from core.log_masking import EMAIL
from core.proposals.models import Proposal
from tests.ai import FakeAi
from tests.company import as_, boss

pytestmark = pytest.mark.django_db


def prepared() -> dict[str, Mapping[str, object]]:
    """What a perfect model would say."""
    return {one.text: dict(one.expected) for one in examples()}


def test_there_are_twenty_different_mails_and_all_are_made_up() -> None:
    mails = examples()

    assert len(mails) == len({one.text for one in mails}) == len({one.name for one in mails}) == 20
    assert {one.expected["line"] for one in mails} == {
        "BIZNES",
        "INSTALACJE",
        "SOFTWARE",
        "SKLEPY",
    }
    # Domains nobody can own, so no mail can ever reach a real person.
    for one in mails:
        for address in EMAIL.findall(one.text):
            assert address.endswith((".test", ".example")), address


def test_perfect_model_scores_everything(fake_ai: type[FakeAi]) -> None:
    fake_ai.answers = prepared()

    score = quality_of(as_(boss()), examples())

    assert (score.hits, score.all, score.misses) == (20, 20, ())
    # Reading is not proposing: the score leaves no work for anybody.
    assert not Proposal.objects.exists()
    assert AiCall.objects.count() == 20


def test_score_says_which_fields_of_which_mail_were_wrong(fake_ai: type[FakeAi]) -> None:
    first, second, third, *_ = examples()
    said = prepared()
    said[first.text] = {**first.expected, "line": "SKLEPY", "due": "2030-01-01"}
    said[second.text] = {**second.expected, "kind": "GIFT"}
    del said[third.text]
    fake_ai.answers = said

    score = quality_of(as_(boss()), examples())

    assert (score.hits, score.all) == (17, 20)
    assert score.misses == (
        Miss(first.name, ("due", "line")),
        Miss(second.name, ("answer",)),
        Miss(third.name, ("answer",)),
    )


def test_need_is_free_text_so_it_only_has_to_be_there(fake_ai: type[FakeAi]) -> None:
    [first, *_] = examples()
    fake_ai.answers = {first.text: {**first.expected, "need": "Inaczej to samo"}}

    score = quality_of(replace(as_(boss()), idempotency_key="k"), [first])

    assert score.hits == 1
