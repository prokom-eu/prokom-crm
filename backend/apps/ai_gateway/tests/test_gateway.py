"""The only way to a model: what may leave, who may ask, what stays written (docs/10 §3)."""

from collections.abc import Mapping
from dataclasses import replace
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from pytest_django.fixtures import Settings

from apps.ai_gateway.application.errors import (
    AiAlreadyAskedError,
    AiAnswerError,
    AiLimitReachedError,
    AiMayNotSeeError,
    AiOffError,
    AiTextTooLongError,
)
from apps.ai_gateway.application.gateway import (
    AiRecord,
    AskedInsideActionError,
    Form,
    InvalidOriginError,
    Question,
    ask,
)
from apps.ai_gateway.application.ports import AiUnavailableError, Usage
from apps.ai_gateway.models import AiCall, CallState
from core.actions.application.context import Context, Run
from core.actions.application.idempotency import MissingKeyError
from core.auth.models import StaffUser
from core.calendar.clock import FixedClock
from core.dataclass.classes import DataClass
from core.domain.lines import BusinessLine
from core.events.models import Event
from core.modules.tests.builders import turn
from core.permissions.application.access import AccessDeniedError
from core.permissions.application.records import RecordDeniedError
from core.permissions.registry import registry
from core.permissions.roles import Role
from core.settings.application.commands import change_setting
from tests.ai import TEXT, FakeAi, mail
from tests.company import as_, boss, customer, seller

pytestmark = pytest.mark.django_db
LIMIT = "ai_gateway.monthly_limit_usd"


def _read(content: Mapping[str, object]) -> str:
    return str(content["need"])


QUESTION = Question(
    purpose="example.read",
    instruction="Say what the customer needs.",
    form=Form({"need": "in one sentence"}, _read),
    texts=(mail(),),
)


def test_answer_comes_back_as_the_form_of_the_question(fake_ai: type[FakeAi]) -> None:
    answered = ask(as_(boss()), QUESTION)

    call = AiCall.objects.get()
    [prompt] = fake_ai.sent
    assert answered.content == "Cztery kamery do pensjonatu"
    assert answered.call_id == call.pk
    assert prompt.instruction == QUESTION.instruction
    # Foreign text travels apart from the instruction, as a quotation.
    assert prompt.quotes == (TEXT,)


def test_every_call_says_who_asked_why_about_what_and_for_how_much(fake_ai: type[FakeAi]) -> None:
    hotel = customer()

    ask(
        as_(boss()),
        replace(QUESTION, records=(AiRecord(hotel, view="customers.view"),)),
    )

    call = AiCall.objects.get()
    assert (call.asked_by, call.purpose, call.model) == (boss(), "example.read", fake_ai.name)
    assert call.sources == [f"customers.customer:{hotel.pk}", "mail:example"]
    assert (call.state, call.tokens_in, call.tokens_out) == (CallState.ANSWERED, 100, 20)
    assert call.cost_usd == Decimal("0.003")
    assert call.started_at
    assert call.finished_at
    events = Event.objects.filter(subject_id=call.pk).order_by("id")
    assert [one.type for one in events] == ["ai.call.started", "ai.call.finished"]
    assert "kamer" not in str([one.payload for one in events])


def test_empty_provider_means_that_ai_is_off(settings: Settings, fake_ai: type[FakeAi]) -> None:
    settings.AI_MODEL_ADAPTER = ""

    with pytest.raises(AiOffError):
        ask(as_(boss()), QUESTION)

    assert not AiCall.objects.exists()
    assert fake_ai.sent == []


def test_module_turned_off_stops_the_question(fake_ai: type[FakeAi]) -> None:
    turn("ai_gateway", on=False, user=boss())

    with pytest.raises(AiOffError):
        ask(as_(boss()), QUESTION)

    assert fake_ai.sent == []


def test_answer_that_comes_after_the_switch_was_used_is_thrown_away(
    fake_ai: type[FakeAi], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The call has left already, so its cost is written down, but nobody uses the answer."""
    answer = fake_ai.answer

    def slow(self: FakeAi, prompt: Any) -> Any:
        turn("ai_gateway", on=False, user=boss())
        return answer(self, prompt)

    monkeypatch.setattr(fake_ai, "answer", slow)

    with pytest.raises(AiOffError):
        ask(as_(boss()), QUESTION)

    assert AiCall.objects.get().cost_usd == Decimal("0.003")


def test_person_without_the_right_does_not_ask(fake_ai: type[FakeAi]) -> None:
    with pytest.raises(AccessDeniedError):
        ask(as_(seller()), QUESTION)

    assert fake_ai.sent == []


def _with_the_right(user: StaffUser, monkeypatch: pytest.MonkeyPatch) -> StaffUser:
    known = dict(registry._permissions)
    known["ai_gateway.use"] = replace(known["ai_gateway.use"], roles={Role(user.role)})
    monkeypatch.setattr(registry, "_permissions", known)
    return user


def test_record_the_person_does_not_see_does_not_leave(
    fake_ai: type[FakeAi], monkeypatch: pytest.MonkeyPatch
) -> None:
    anna = _with_the_right(seller(), monkeypatch)
    shop = customer("Sklep Zmyślony", BusinessLine.SHOPS)

    with pytest.raises(RecordDeniedError):
        ask(as_(anna), replace(QUESTION, records=(AiRecord(shop, view="customers.view"),)))
    with pytest.raises(AccessDeniedError):
        ask(as_(anna), replace(QUESTION, records=(AiRecord(shop, view="settings.manage"),)))

    assert fake_ai.sent == []


@pytest.mark.parametrize("secret", [DataClass.CONFIDENTIAL, DataClass.NEVER_FOR_AI, "", None])
def test_text_that_is_not_cleared_does_not_leave(fake_ai: type[FakeAi], secret: Any) -> None:
    """A real mail is confidential, so nothing real can go out before Krystian's decision."""
    with pytest.raises(AiMayNotSeeError):
        ask(as_(boss()), replace(QUESTION, texts=(mail(data_class=secret),)))

    assert fake_ai.sent == []
    assert not AiCall.objects.exists()


def test_dictionary_instead_of_a_record_is_refused(fake_ai: type[FakeAi]) -> None:
    raw: Any = AiRecord({"purchase_price": "90.00"}, view="customers.view")  # type: ignore[arg-type]  # why: this is the attack

    with pytest.raises(TypeError):
        ask(as_(boss()), replace(QUESTION, records=(raw,)))

    assert fake_ai.sent == []


def test_too_long_text_is_refused_instead_of_cut(fake_ai: type[FakeAi]) -> None:
    with pytest.raises(AiTextTooLongError):
        ask(as_(boss()), replace(QUESTION, texts=(mail("a" * 20_001),)))

    assert fake_ai.sent == []


def test_origin_cannot_carry_an_address_into_the_log() -> None:
    with pytest.raises(InvalidOriginError):
        replace(mail(), origin="mail:anna@przyklad.pl")


def test_limit_stops_ai(fake_ai: type[FakeAi]) -> None:
    change_setting(as_(boss()), key=LIMIT, value=1)
    fake_ai.worst = Decimal("0.60")
    fake_ai.usage = Usage(1, 1, Decimal("0.50"))
    ask(as_(boss()), QUESTION)

    with pytest.raises(AiLimitReachedError):
        ask(as_(boss()), QUESTION)

    assert AiCall.objects.count() == len(fake_ai.sent) == 1


def test_limit_of_zero_stops_also_a_free_model(fake_ai: type[FakeAi]) -> None:
    change_setting(as_(boss()), key=LIMIT, value=0)
    fake_ai.worst = Decimal(0)

    with pytest.raises(AiLimitReachedError):
        ask(as_(boss()), QUESTION)


def test_month_starts_on_the_clock_of_the_company(fake_ai: type[FakeAi]) -> None:
    change_setting(as_(boss()), key=LIMIT, value=1)
    fake_ai.worst, fake_ai.usage = Decimal("0.90"), Usage(1, 1, Decimal("0.90"))
    midnight = datetime(2027, 2, 1, tzinfo=ZoneInfo("Europe/Warsaw"))
    just_before = replace(as_(boss()), clock=FixedClock(midnight - timedelta(seconds=1)))
    ask(just_before, QUESTION)

    with pytest.raises(AiLimitReachedError):
        ask(replace(just_before, idempotency_key="k2"), QUESTION)
    ask(replace(just_before, idempotency_key="k3", clock=FixedClock(midnight)), QUESTION)

    assert len(fake_ai.sent) == 2


def test_call_without_an_answer_counts_as_the_most_it_could_cost(fake_ai: type[FakeAi]) -> None:
    fake_ai.answers = {}

    with pytest.raises(AiUnavailableError):
        ask(as_(boss()), QUESTION)

    call = AiCall.objects.get()
    assert (call.state, call.cost_usd) == (CallState.FAILED, Decimal("0.05"))


def test_answer_that_does_not_fit_the_form_is_refused_without_quoting_it(
    fake_ai: type[FakeAi],
) -> None:
    def refuse(_content: Mapping[str, object]) -> str:
        raise AiAnswerError

    with pytest.raises(AiAnswerError) as caught:
        ask(as_(boss()), replace(QUESTION, form=Form({}, refuse)))

    assert AiCall.objects.get().state == CallState.ANSWERED
    assert "kamer" not in str(caught.value)
    assert fake_ai.sent


def test_second_click_does_not_pay_twice(fake_ai: type[FakeAi]) -> None:
    ask(as_(boss(), "k1"), QUESTION)

    with pytest.raises(AiAlreadyAskedError):
        ask(as_(boss(), "k1"), QUESTION)
    with pytest.raises(MissingKeyError):
        ask(replace(as_(boss()), idempotency_key=""), QUESTION)

    assert len(fake_ai.sent) == 1


def test_model_is_not_asked_inside_an_action(fake_ai: type[FakeAi]) -> None:
    """The transaction would wait for the model, and taken back it would hide the cost."""
    inside: Context = replace(as_(boss()), run=Run(emits="x.y", protected=True))

    with pytest.raises(AskedInsideActionError):
        ask(inside, QUESTION)

    assert fake_ai.sent == []


def test_nothing_from_the_text_shows_in_what_gets_logged(fake_ai: type[FakeAi]) -> None:
    ask(as_(boss()), QUESTION)

    [prompt] = fake_ai.sent
    call = AiCall.objects.get()
    for shown in (repr(QUESTION), repr(prompt), repr(mail()), repr(call), str(call)):
        assert "kamer" not in shown
