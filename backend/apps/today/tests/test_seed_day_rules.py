"""When the practice day may be made and what may be in it. Apart from `test_seed_day.py`, because
there the day already waits in the database for every test.
"""

import re
from collections import Counter
from datetime import datetime

import pytest
from django.core.management import CommandError, call_command
from django.test import override_settings

from apps.today.application.queries import my_day
from apps.today.practice.cases import CASES
from apps.today.practice.customers import CUSTOMERS
from apps.today.practice.work import COMMENTS, DRAFTS, PROMISES, TASKS
from apps.today.tests.practice import practising, seed
from core.calendar.business_calendar import COMPANY_ZONE
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


# why: every hour needs a seed of its own, and one takes a few seconds.
@pytest.mark.slow
@pytest.mark.parametrize(
    "at",
    [
        pytest.param(datetime(2027, 1, 1, 4, 0, tzinfo=COMPANY_ZONE), id="holiday at night"),
        pytest.param(datetime(2027, 1, 16, 0, 5, tzinfo=COMPANY_ZONE), id="just after midnight"),
        pytest.param(datetime(2027, 3, 29, 12, 0, tzinfo=COMPANY_ZONE), id="after clocks change"),
    ],
)
def test_seed_works_at_any_hour(at: datetime) -> None:
    seed(at)

    assert my_day(practising(Role.SALES), now=at).reaction.answers


@override_settings(DEBUG=True)
def test_seed_needs_the_practice_accounts_first() -> None:
    with pytest.raises(CommandError, match="seed_demo"):
        call_command("seed_day")


def test_nobody_real_is_in_the_practice_data() -> None:
    everything = (*CUSTOMERS, *CASES, *TASKS, *PROMISES, *COMMENTS, *DRAFTS)
    # Moments are functions, and `repr` gives them an address in memory.
    said = re.sub(r"0x[0-9A-Fa-f]+", "", "\n".join(map(repr, everything)))
    digits = [re.sub(r"\D", "", one) for one in re.findall(r"\d(?:[ -]?\d){8,}", said)]
    people = [one for each in CUSTOMERS for one in (each.person, each.second_person) if one]
    phones = [phone for *_, phone in people] + [one.phone for one in DRAFTS if one.phone]

    assert len(digits) > len(CUSTOMERS)
    assert [one for one in digits if not one.startswith(("6000000", "000"))] == []
    assert [one for one in phones if not re.fullmatch(r"600 000 0\d\d", one)] == []
    assert [one.nip for one in CUSTOMERS if one.nip and not one.nip.startswith("000")] == []
    assert Counter(one.name for one in CUSTOMERS).most_common(1)[0][1] == 1
