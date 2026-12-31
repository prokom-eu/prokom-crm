"""Every case agreed for the bar (docs/22 §3, KA 5 of step 1.10)."""

import json
import re
from dataclasses import replace
from datetime import date, datetime, time
from typing import Any

import pytest
from django.conf import settings

from core.calendar.business_calendar import COMPANY_ZONE
from core.command.domain.sentence import (
    Alias,
    Named,
    Need,
    Proposal,
    Usual,
    Verb,
    Warned,
    World,
    understand,
)
from core.command.domain.words import beginning, likeness
from core.domain.ids import new_id
from core.domain.text import plain_text

CASES = [
    json.loads(line)
    for line in (settings.BASE_DIR.parent / "shared/test-vectors/commands.jsonl")
    .read_text(encoding="utf-8")
    .splitlines()
]
VERBS = (
    Verb(
        kind="reminder",
        starts=("przypomnij", "przypomnij mi"),
        needs=(Need.TEXT, Need.TIME),
    ),
    Verb(
        kind="task",
        starts=("zadanie",),
        for_somebody=True,
        needs=(Need.TEXT, Need.TIME),
        usual=Usual.CLOSING,
    ),
    Verb(
        kind="call",
        starts=("zadzwon", "zadzwon do"),
        about_customer=True,
        needs=(Need.NUMBER,),
    ),
    Verb(kind="offer", starts=("oferta",), about_customer=True),
    Verb(kind="visit", starts=("umow wizyte",), about_customer=True),
)
WATRA = Named(
    new_id(),
    "Karczma Watra",
    (Alias("Maria Zmyślona", "+48600000001", is_person=True),),
    "+48600000001",
    "INSTALACJE",
)
HALNY = Named(new_id(), "Hotel Halny")
JODLA = Named(new_id(), "Pensjonat Jodła")
CUSTOMERS = (WATRA, HALNY, JODLA, Named(new_id(), "Zajazd Luboń"))
PAWEL = Named(new_id(), "Paweł Próbny")


def number_of(text: str) -> tuple[str, str] | None:
    """The app of customers knows numbers; here only the two from the cases."""
    digits = re.sub(r"\D", "", text)
    known = {"1234563218": ("tax_id", digits), "600000000": ("phone", f"+48{digits}")}
    return known.get(digits)


def warning_on(day: date) -> Warned | None:
    if day == date(2027, 1, 1):
        return Warned.HOLIDAY
    return Warned.WEEKEND if day.weekday() > 4 else None


def at(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=COMPANY_ZONE)


WORLD = World(
    now=at("2026-12-28T09:31"),
    opens=time(9),
    closes=time(17),
    warning_on=warning_on,
    verbs=VERBS,
    number_of=number_of,
    customers=lambda _words: CUSTOMERS,
    colleagues=lambda _verb: (PAWEL, Named(new_id(), "Krystian Próbny")),
)


def one(text: str, world: World = WORLD) -> Proposal:
    [proposal] = understand(text, world)
    return proposal


def bistro(name: str, *people: str) -> Named:
    also = tuple(Alias(one, f"+4860000001{at}", is_person=True) for at, one in enumerate(people))
    return Named(new_id(), f"Bistro {name}", also, "+48600000010")


def knowing(*customers: Named) -> World:
    return replace(WORLD, customers=lambda _words: customers)


def said(proposal: Proposal, name: str) -> object:
    """A field of the case as the proposal says it."""
    amount, moment = proposal.amount, proposal.at
    fields: dict[str, object] = {
        "customer": proposal.customer and proposal.customer.name,
        "assignee": proposal.assignee.name.split()[0] if proposal.assignee else "self",
        "line": proposal.customer and proposal.customer.line,
        "at": moment and moment.replace(tzinfo=None).isoformat(timespec="minutes"),
        "due": moment and moment.date().isoformat(),
        "title": proposal.text,
        "text": proposal.text,
        "needs": list(proposal.needs),
        "warning": proposal.warning,
        "tax_id": proposal.number,
        "phone": proposal.number,
        "net": amount and str(amount.net.amount),
        "vat": amount and str(amount.vat.amount),
        "gross": amount and str(amount.gross.amount),
    }
    return fields[name]


@pytest.mark.parametrize("case", CASES, ids=[case["text"] for case in CASES])
def test_sentence_means_what_was_agreed(case: dict[str, Any]) -> None:
    proposal = one(case["text"], replace(WORLD, now=at(case["now"])))

    assert proposal.kind == case["kind"]
    assert {name: said(proposal, name) for name in case["expected"]} == case["expected"]


@pytest.mark.parametrize(
    ("said_on", "text", "expected"),
    [
        ("2026-12-30T10:00", "w środę", "2027-01-06T09:00"),
        ("2026-12-28T09:31", "o 14", "2026-12-28T14:00"),
        ("2026-12-28T09:31", "o 8", "2026-12-29T08:00"),
        ("2026-12-28T09:31", "4.01 o 8:15", "2027-01-04T08:15"),
        ("2026-12-28T09:31", "28 grudnia o 12", "2026-12-28T12:00"),
        ("2026-12-28T09:31", "za 3 dni", "2026-12-31T09:00"),
        ("2026-12-28T09:31", "za tydzień", "2027-01-04T09:00"),
        ("2026-12-28T09:31", "4 stycznia 2028", "2028-01-04T09:00"),
    ],
)
def test_time_is_counted_from_now(said_on: str, text: str, expected: str) -> None:
    proposal = one(f"przypomnij serwis {text}", replace(WORLD, now=at(said_on)))

    assert (proposal.text, proposal.at) == ("serwis", at(expected))


@pytest.mark.parametrize("text", ["31 lutego", "o 25", "12.50 zł"])
def test_what_is_not_a_time_stays_in_the_text(text: str) -> None:
    proposal = one(f"przypomnij serwis {text}")

    assert proposal.at is None
    assert proposal.needs == (Need.TIME,)
    assert text.rsplit(maxsplit=1)[-1] in proposal.text


@pytest.mark.parametrize(
    ("text", "warning"),
    [
        ("dziś o 8", Warned.PAST),
        ("w sobotę", Warned.WEEKEND),
        ("jutro", None),
        ("jutro o 7", Warned.AFTER_HOURS),
        ("w piątek 8 stycznia", None),
        ("w środę 8 stycznia", Warned.UNSURE),
    ],
)
def test_bad_time_is_kept_with_a_warning(text: str, warning: Warned | None) -> None:
    assert one(f"przypomnij serwis {text}").warning == warning


def test_task_without_an_hour_ends_with_the_day_of_work() -> None:
    assert one("zadanie sprawdzić kopie jutro").at == at("2026-12-29T17:00")


@pytest.mark.parametrize(
    "text", ["Zajeździe Luboń", "zajazdem Luboń", "LUBONIU", "Pawłowi", "Pawłem", "dla Pawła"]
)
def test_name_is_known_in_every_case(text: str) -> None:
    [proposal] = understand(f"zadanie dla {text.removeprefix('dla ')} sprawdzić kopie", WORLD)

    who = proposal.assignee or proposal.customer
    assert who is not None
    assert who.name in {"Zajazd Luboń", "Paweł Próbny"}


def test_somebody_unknown_stays_in_the_text() -> None:
    proposal = one("zadanie dla Zenona sprawdzić kopie")

    assert proposal.assignee is None
    assert "Zenona" in proposal.text


def test_two_customers_with_one_name_are_two_proposals() -> None:
    other = bistro("Zmyślone", "Maria Próbna")
    world = replace(WORLD, customers=lambda _words: (*CUSTOMERS, other))

    proposals = understand("przypomnij Maria jutro", world)

    assert {proposal.customer for proposal in proposals} == {WATRA, other}


def test_name_that_fits_too_many_points_at_nobody() -> None:
    many = tuple(bistro(str(at), "Maria Próbna") for at in range(4))

    assert one("przypomnij Maria jutro", replace(WORLD, customers=lambda _w: many)).customer is None


@pytest.mark.parametrize("text", ["przypomnij o hotelu jutro", "przypomnij pensjonat jutro"])
def test_kind_of_a_place_is_not_a_name(text: str) -> None:
    assert one(text).customer is None


@pytest.mark.parametrize("text", ["zadzwoń do Zenona", "oferta dla Nikogo", "zadzwoń"])
def test_command_about_nobody_we_know_is_something_to_write_down(text: str) -> None:
    assert one(text) == Proposal(kind="draft", text=text)


def test_command_that_a_person_does_not_have_looks_the_same() -> None:
    world = replace(WORLD, verbs=())

    assert one("zadzwoń do Hotelu Halny", world).kind == "draft"
    assert one("zadanie sprawdzić kopie", world).kind == "draft"


def test_verb_must_be_a_whole_word() -> None:
    assert one("zadaniem jest naprawa").kind == "draft"


@pytest.mark.parametrize("text", ["99999999999999 netto", "?!", "", "12"])
def test_nonsense_is_not_an_error(text: str) -> None:
    assert one(text).kind in {"unknown", "draft"}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("o 5 po południu", "2026-12-28T17:00"),
        ("jutro o 9 rano", "2026-12-29T09:00"),
        ("w piątek 8 stycznia o 10", "2027-01-08T10:00"),
        ("5.01.27", "2027-01-05T09:00"),
        ("12.01", "2027-01-12T09:00"),
    ],
)
def test_time_said_in_other_words(text: str, expected: str) -> None:
    proposal = one(f"przypomnij {text} serwis")

    assert (proposal.text, proposal.at) == ("serwis", at(expected))


@pytest.mark.parametrize(
    "text",
    [
        "faktura 10.12 netto",
        "cena 12.05 PLN",
        "kupić kabel 3.12 m",
        "sprawdzić 192.168.10.12",
        "zapytać o 2 kamery",
        "umowy o 9 nowych kamerach",
        "wydruk w skali 1:10",
    ],
)
def test_prices_lengths_and_numbers_of_things_are_no_time(text: str) -> None:
    proposal = one(f"przypomnij {text}")

    assert (proposal.text, proposal.at) == (text, None)


@pytest.mark.parametrize(
    ("said_name", "other"),
    [("Marcie", "Marek"), ("Karola", "Król"), ("Heleny", "Halny"), ("Basi", "Bosa")],
)
def test_two_different_names_are_not_one(said_name: str, other: str) -> None:
    assert likeness(plain_text(said_name), plain_text(other)) == 0


@pytest.mark.parametrize(
    ("said_name", "name"),
    [
        ("Dębu", "Dąb"),
        ("Orła", "Orzeł"),
        ("Marka", "Marek"),
        ("Pawłowi", "Paweł"),
        ("Zajeździe", "Zajazd"),
        ("aptece", "Apteka"),
        ("Marcie", "Marta"),
        ("Eli", "Ela"),
        ("Wiśniewskiej", "Wiśniewska"),
    ],
)
def test_form_of_a_name_is_known_and_can_be_searched(said_name: str, name: str) -> None:
    word = plain_text(said_name)

    assert likeness(word, plain_text(name)) > 0
    assert re.match(beginning(word), plain_text(name))


def test_number_is_of_the_person_who_is_named() -> None:
    world = knowing(bistro("Zmyślone", "Anna Próbna", "Zenon Zmyślony"))

    called = [one(f"zadzwoń do {who}", world) for who in ("Bistro Zmyślone", "Zenona", "Anny")]

    assert [(each.person, each.number[-1]) for each in called] == [
        ("", "0"),
        ("Zenon Zmyślony", "1"),
        ("Anna Próbna", "0"),
    ]


def test_person_without_a_number_does_not_get_somebody_elses() -> None:
    nobody = Named(new_id(), "Bistro", (Alias("Zenon Próbny", is_person=True),), "+48600000010")

    proposal = one("zadzwoń do Zenona", knowing(nobody))

    assert (proposal.number, proposal.needs) == ("", (Need.NUMBER,))


@pytest.mark.parametrize(
    ("text", "warning"),
    [
        ("zadzwoń do Marka", None),
        ("zadzwoń do Marka Zmyślonego", None),
        ("zadzwoń do Marka z Bistro", None),
        ("zadzwoń do Marka Nowaka", Warned.UNSURE),
        ("przypomnij o Marku Nowaku", Warned.UNSURE),
        ("przypomnij Marek kamery", None),
    ],
)
def test_another_surname_is_not_the_same_person(text: str, warning: Warned | None) -> None:
    assert one(text, knowing(bistro("Pod Lipą", "Marek Zmyślony"))).warning == warning


def test_two_people_with_one_name_in_one_place_need_a_look() -> None:
    world = knowing(bistro("Pod Lipą", "Anna Próbna", "Anna Zmyślona"))

    assert one("zadzwoń do Anny", world).warning == Warned.UNSURE
    assert one("zadzwoń do Anny Zmyślonej", world).person == "Anna Zmyślona"


def test_too_many_pairs_leave_every_customer_and_ask_about_the_person() -> None:
    places = [bistro(name, "Maria Próbna") for name in ("Pierwsze", "Drugie", "Trzecie")]
    other = Named(new_id(), "Paweł Zmyślony")
    world = replace(knowing(*places), colleagues=lambda _verb: (PAWEL, other))

    proposals = understand("zadanie dla Pawła Maria jutro", world)

    assert [each.customer for each in proposals] == places
    assert {(each.assignee, each.needs) for each in proposals} == {(None, (Need.PERSON,))}


@pytest.mark.parametrize(
    ("text", "gross"), [("100000000 brutto", "100000000.00"), ("500000000 netto", "615000000.00")]
)
def test_big_amount_is_counted_too(text: str, gross: str) -> None:
    amount = one(text).amount

    assert amount is not None
    assert str(amount.gross.amount) == gross
