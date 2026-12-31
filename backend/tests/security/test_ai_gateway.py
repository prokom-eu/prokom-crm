"""Ways around the limit, the switch and the filter of the AI gateway (docs/10 §3, docs/21 §4)."""

import io
import logging
import traceback
from collections.abc import Iterator, MutableMapping
from decimal import Decimal
from types import ModuleType

import pytest
import structlog
from django.db import transaction
from pytest_django.fixtures import Settings

from apps.ai_gateway.application.commands import begin_call, finish_call
from apps.ai_gateway.application.errors import (
    AiAlreadyAskedError,
    AiAnswerError,
    AiLimitReachedError,
    AiOffError,
)
from apps.ai_gateway.application.mail import propose_case_from_mail
from apps.ai_gateway.application.ports import AiUnavailableError, Prompt, Reply, Usage
from apps.ai_gateway.models import AiCall
from core.dataclass.classes import DataClass
from core.modules.application.commands import switch_module
from core.permissions.application.records import RecordDeniedError
from core.proposals.models import Proposal
from core.settings.application.commands import change_setting
from tests.ai import TEXT, FakeAi, answer, mail, turn_ai_on
from tests.company import as_, boss
from tests.parallel import at_the_same_moment


@pytest.fixture
def fake_ai(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> type[FakeAi]:
    return turn_ai_on(monkeypatch, settings)


@pytest.fixture
def capture_logs() -> Iterator[list[MutableMapping[str, object]]]:
    with structlog.testing.capture_logs() as logs:
        yield logs


@pytest.mark.django_db(transaction=True)
def test_questions_asked_at_once_do_not_get_past_the_limit(
    monkeypatch: pytest.MonkeyPatch, settings: Settings
) -> None:
    fake = turn_ai_on(monkeypatch, settings)
    monkeypatch.setattr(fake, "worst", Decimal("0.40"))
    monkeypatch.setattr(fake, "usage", Usage(1, 1, Decimal("0.40")))
    user = boss()
    change_setting(as_(user), key="ai_gateway.monthly_limit_usd", value=1)

    results = at_the_same_moment(*[lambda: propose_case_from_mail(as_(user), mail())] * 4)

    assert [type(one) for one in results].count(AiLimitReachedError) == 2
    assert len(fake.sent) == AiCall.objects.count() == 2


@pytest.mark.django_db(transaction=True)
def test_one_click_sent_twice_at_once_pays_once(
    monkeypatch: pytest.MonkeyPatch, settings: Settings
) -> None:
    fake = turn_ai_on(monkeypatch, settings)
    user = boss()

    results = at_the_same_moment(*[lambda: propose_case_from_mail(as_(user, "k1"), mail())] * 2)

    assert len(fake.sent) == AiCall.objects.count() == Proposal.objects.count() == 1
    assert [type(one) for one in results].count(AiAlreadyAskedError) == 1


@pytest.mark.django_db
def test_switch_of_the_owner_stops_ai_at_once(fake_ai: type[FakeAi]) -> None:
    switch_module(as_(boss()), module="ai_gateway", enabled=False)

    with pytest.raises(AiOffError):
        propose_case_from_mail(as_(boss()), mail())

    assert fake_ai.sent == []


@pytest.mark.django_db
def test_finished_call_cannot_be_made_cheaper(fake_ai: type[FakeAi]) -> None:
    propose_case_from_mail(as_(boss()), mail())
    call = AiCall.objects.get()

    with pytest.raises(RecordDeniedError):
        finish_call(as_(boss()), call_id=call.pk, usage=Usage(0, 0, Decimal(0)))

    call.refresh_from_db()
    assert call.cost_usd == fake_ai.usage.cost_usd


@pytest.mark.django_db
def test_negative_cost_does_not_buy_more_questions(fake_ai: type[FakeAi]) -> None:
    with pytest.raises(Exception, match="aicall_cost_not_negative"):
        begin_call(as_(boss()), purpose="x", sources=[], model=fake_ai.name, worst_cost=Decimal(-1))


@pytest.mark.django_db
def test_text_of_a_mail_does_not_reach_the_logs(
    fake_ai: type[FakeAi], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Neither the mail nor the answer, whichever step fails, with the whole chain of causes."""
    output = io.StringIO()
    handler = logging.getHandlerByName("console")
    assert isinstance(handler, logging.StreamHandler)
    monkeypatch.setattr(handler, "stream", output)
    tried = [
        (mail("Kamery dla Hotelu Tajnego"), AiUnavailableError),
        (mail(), AiAnswerError),
        (mail("Hotel Tajny " * 2000), None),
        (mail("Hotel Tajny", data_class=DataClass.CONFIDENTIAL), None),
    ]
    fake_ai.answers = {TEXT: answer(line="Hotel Tajny")}

    for sent, expected in tried:
        try:
            propose_case_from_mail(as_(boss()), sent)
        except Exception as error:  # noqa: BLE001 why: the test looks at every error
            assert expected is None or type(error) is expected
            structlog.get_logger("x").exception("nie udało się")
        else:
            pytest.fail("every one of them should be refused")

    logged = output.getvalue()
    assert logged.count("Traceback") >= len(tried)
    assert "Tajn" not in logged
    assert "kamer" not in logged.lower().replace("mail_reader", "")


@pytest.mark.django_db
def test_error_of_a_library_that_quotes_the_question_does_not_reach_the_logs(
    fake_ai: type[FakeAi], monkeypatch: pytest.MonkeyPatch
) -> None:
    text = " ".join(["Hotel", "Zmyślony"])

    def crash(_self: FakeAi, prompt: Prompt) -> Reply:
        raise ValueError(prompt.quotes)

    monkeypatch.setattr(fake_ai, "answer", crash)

    with pytest.raises(AiUnavailableError) as caught:
        propose_case_from_mail(as_(boss()), mail(text))

    assert text not in "".join(traceback.format_exception(caught.value))
    # The provider may still charge for it, so the reservation stays.
    call = AiCall.objects.get()
    assert (call.state, call.cost_usd) == ("FAILED", fake_ai.worst)


@pytest.mark.django_db
def test_call_dearer_than_promised_is_noticed_and_counts_in_full(
    fake_ai: type[FakeAi], capture_logs: list[MutableMapping[str, object]]
) -> None:
    fake_ai.usage = Usage(1, 1, Decimal(500))

    propose_case_from_mail(as_(boss()), mail())

    assert [one["event"] for one in capture_logs] == ["ai_cost_over_reservation"]
    with pytest.raises(AiLimitReachedError):
        propose_case_from_mail(as_(boss()), mail())


@pytest.mark.django_db(transaction=True)
def test_question_inside_a_transaction_does_not_leave(
    monkeypatch: pytest.MonkeyPatch, settings: Settings
) -> None:
    """Taken back, the transaction would take the cost and the trace with it."""
    fake = turn_ai_on(monkeypatch, settings)
    user = boss()

    with pytest.raises(RuntimeError, match="durable"), transaction.atomic():
        propose_case_from_mail(as_(user), mail())

    assert fake.sent == []


def test_production_has_no_model_until_somebody_names_it(prod: ModuleType) -> None:
    assert prod.AI_MODEL_ADAPTER == ""
