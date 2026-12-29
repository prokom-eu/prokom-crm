"""A case with an owner and a next step, or one to take (KA 1, 4 and 5 of step 1.4)."""

import json
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from django.conf import settings
from django.db import IntegrityError, transaction

from apps.cases.application import errors
from apps.cases.application.answer_time import ANSWER_MINUTES, answer_by
from apps.cases.application.commands import create_case
from apps.cases.application.dto import CaseData, NextStep
from apps.cases.domain.progress import CaseKind
from apps.cases.models import Case
from apps.cases.tests.builders import ASKED, CALL, at, new_case, start_data
from apps.customers.application.commands import archive_customer
from apps.customers.application.errors import CustomerClosedError
from core.auth.tests.builders import NOW
from core.domain.lines import BusinessLine
from core.domain.money import Money
from core.permissions.application.records import RecordDeniedError
from core.settings.application.commands import change_setting
from tests.company import as_, boss, customer, merged, seller

pytestmark = pytest.mark.django_db
BUSINESS, SHOPS = BusinessLine.BUSINESS, BusinessLine.SHOPS
WARSAW = ZoneInfo("Europe/Warsaw")
VECTORS = Path(settings.BASE_DIR).parent / "shared/test-vectors/workdays-working-minutes.jsonl"


def create(**inputs: object) -> Case:
    start_data()
    wanted = {"line": BUSINESS, "kind": CaseKind.SALE, "case": ASKED, **inputs}
    added = create_case(as_(boss()), **wanted)  # type: ignore[arg-type]  # why: given by a test
    return Case.objects.get(pk=added)


def test_new_case_waits_for_somebody_to_take_it() -> None:
    case = new_case()

    assert (case.owner, case.next_step, case.next_step_at) == (None, "", None)
    assert case.stage.name == "zapytanie"
    assert case.number == "S/2027/00001"


def test_case_with_an_owner_has_a_next_step() -> None:
    owner = seller()

    case = create(owner_id=owner.pk, next_step=CALL)

    assert (case.owner, case.next_step, case.next_step_at) == (owner, CALL.text, CALL.at)


def test_owner_without_a_next_step_is_refused() -> None:
    with pytest.raises(errors.CaseNextStepMissingError):
        create(owner_id=seller().pk)
    with pytest.raises(errors.CaseNextStepMissingError):
        create(owner_id=seller(email="b@example.test").pk, next_step=NextStep(" ", CALL.at))
    assert not Case.objects.exists()


def test_next_step_without_an_owner_is_refused() -> None:
    with pytest.raises(errors.CaseOwnerMissingError):
        create(next_step=CALL)


def test_next_step_is_ahead() -> None:
    with pytest.raises(errors.CaseNextStepInThePastError):
        create(owner_id=seller().pk, next_step=NextStep("Zadzwoń", NOW))


def test_owner_has_to_see_the_case() -> None:
    of_shops = seller(SHOPS)

    with pytest.raises(errors.CaseOwnerWithoutAccessError):
        create(owner_id=of_shops.pk, next_step=CALL)
    assert not Case.objects.exists()


def test_case_says_what_it_is_about() -> None:
    with pytest.raises(errors.CaseTitleMissingError):
        create(case=CaseData(title="  "))


def test_value_is_in_polish_money_and_not_below_zero() -> None:
    assert new_case(estimated=Money(Decimal("1200.50"))).estimated_net == Decimal("1200.50")
    for wrong in (Money(Decimal(-1)), Money(Decimal(1), "EUR")):
        with pytest.raises(errors.InvalidCaseValueError):
            new_case(estimated=wrong)


def test_kind_without_stages_is_refused() -> None:
    with pytest.raises(errors.ProcessMissingError):
        create(kind=CaseKind.TENDER)


def test_person_of_another_line_cannot_add_a_case_to_it() -> None:
    start_data()

    with pytest.raises(RecordDeniedError):
        create_case(as_(seller(SHOPS)), line=BUSINESS, kind=CaseKind.SALE, case=ASKED)


def test_customer_has_the_line_of_the_case() -> None:
    of_shops = customer("Szkoła (przykład)", SHOPS)

    with pytest.raises(errors.CaseCustomerOfOtherLineError):
        new_case(customer_id=of_shops.pk)
    assert new_case(SHOPS, customer_id=of_shops.pk).customer_id == of_shops.pk


def test_customer_that_the_person_does_not_see_is_refused() -> None:
    start_data()
    hidden = customer("Szkoła (przykład)", SHOPS)
    asked = CaseData(title="Kamery", customer_id=hidden.pk)

    with pytest.raises(RecordDeniedError):
        create_case(as_(seller()), line=BUSINESS, kind=CaseKind.SALE, case=asked)


def test_merged_customer_leads_to_the_present_card() -> None:
    merge = merged()

    assert new_case(customer_id=merge.source_id).customer_id == merge.target_id


def test_archived_customer_gets_no_new_case() -> None:
    old = customer()
    archive_customer(as_(boss()), customer_id=old.pk)

    with pytest.raises(CustomerClosedError):
        new_case(customer_id=old.pk)


def test_same_key_adds_one_case() -> None:
    start_data()
    user = boss()
    first, again = (
        create_case(as_(user, "klucz-1"), line=BUSINESS, kind=CaseKind.SALE, case=ASKED)
        for _ in range(2)
    )

    assert first == again
    assert Case.objects.count() == 1


def test_numbers_start_again_with_the_year_of_the_company() -> None:
    start_data()
    user = boss()
    # Half an hour into the new year in Rabka, still the old one in UTC.
    party = datetime(2028, 1, 1, 0, 30, tzinfo=WARSAW)
    new_case()
    new_case()

    create_case(at(party, user), line=BUSINESS, kind=CaseKind.SALE, case=ASKED)

    numbers = Case.objects.order_by("number").values_list("number", flat=True)
    assert [*numbers] == ["S/2027/00001", "S/2027/00002", "S/2028/00001"]


@pytest.mark.parametrize("line", VECTORS.read_text(encoding="utf-8").splitlines())
def test_answer_is_promised_in_working_time(line: str) -> None:
    vector = json.loads(line)
    hours = vector["hours"]
    assert (hours["days"], hours["open"], hours["close"]) == ("mon-fri", "09:00", "17:00")
    setting = ANSWER_MINUTES[BUSINESS]
    change_setting(as_(boss()), key=setting.key, value=vector["add_working_minutes"])
    asked, promised = (
        datetime.fromisoformat(vector[name]).replace(tzinfo=WARSAW)
        for name in ("start", "expected")
    )

    assert answer_by(BUSINESS, asked) == promised


def test_business_gets_an_answer_in_an_hour_and_the_others_in_a_day() -> None:
    # Thursday, 10:00 in Rabka.
    hour, day = NOW + timedelta(hours=1), NOW + timedelta(days=1)

    promised = {line: new_case(line).answer_by for line in BusinessLine}

    assert promised.pop(BUSINESS) == hour
    assert {*promised.values()} == {day}


def test_time_counts_from_when_the_customer_asked() -> None:
    before_opening = NOW - timedelta(hours=3)

    case = create(reported_at=before_opening)

    assert case.reported_at == before_opening
    assert case.answer_by == NOW
    with pytest.raises(errors.ReportedInTheFutureError):
        create(reported_at=NOW + timedelta(minutes=1))
    with pytest.raises(errors.ReportedTooLongAgoError):
        create(reported_at=NOW - timedelta(days=367))


def test_number_is_given_once() -> None:
    first, second = new_case(), new_case()

    with pytest.raises(IntegrityError), transaction.atomic():
        Case.objects.filter(pk=second.pk).update(number=first.number)
