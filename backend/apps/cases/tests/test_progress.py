"""Gates on the way (KA 2 of step 1.4)."""

from apps.cases.domain.progress import Gate, GateRule, Step, confirmable, missing_on_the_way

NIP = Gate(GateRule.HAS_NIP, "Dodaj NIP klienta")
NEED = Gate(GateRule.HAS_NEED, "Opisz potrzebę")
OFFER = Gate(GateRule.HAS_ACCEPTED_OFFER, "Poczekaj na akceptację")
STEPS = [Step(4, (OFFER, NIP)), Step(1), Step(2), Step(3, (NIP, NEED))]


def missing(start: int, end: int, *met: GateRule) -> tuple[Gate, ...]:
    return missing_on_the_way(STEPS, start=start, end=end, met=met)


def test_stage_asks_for_what_it_needs() -> None:
    assert missing(2, 3) == (NIP, NEED)
    assert missing(2, 3, GateRule.HAS_NIP) == (NEED,)
    assert missing(2, 3, GateRule.HAS_NIP, GateRule.HAS_NEED) == ()


def test_jump_asks_for_everything_on_the_way_and_once() -> None:
    assert missing(1, 4) == (NIP, NEED, OFFER)


def test_stage_already_passed_asks_for_nothing_more() -> None:
    assert missing(3, 4, GateRule.HAS_NIP) == (OFFER,)
    assert missing(4, 1) == ()
    assert missing(1, 2) == ()


def test_person_cannot_confirm_what_the_system_sees() -> None:
    said = {GateRule.HAS_NIP, GateRule.HAS_NEED, GateRule.HAS_DEPOSIT}

    assert confirmable(said) == {GateRule.HAS_DEPOSIT}
