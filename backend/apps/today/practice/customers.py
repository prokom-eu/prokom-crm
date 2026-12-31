"""Made-up customers. Only a NIP from 000 and a phone 600 000 0xx may stand here."""

from dataclasses import dataclass

from apps.customers.application.kinds import CustomerKind, CustomerSource
from core.domain.lines import BusinessLine

COMPANY, PERSON = CustomerKind.COMPANY, CustomerKind.PERSON
INSTITUTION = CustomerKind.INSTITUTION
FIRM, INSTALL = BusinessLine.BUSINESS, BusinessLine.INSTALLATIONS
SOFT, SHOP = BusinessLine.SOFTWARE, BusinessLine.SHOPS
FROM_PHONE, FROM_SHOP = CustomerSource.PHONE, CustomerSource.SHOP
FROM_WEBSITE, REFERRED = CustomerSource.WEBSITE, CustomerSource.REFERRAL


@dataclass(frozen=True, slots=True, kw_only=True)
class PracticeCustomer:
    name: str
    lines: tuple[BusinessLine, ...]
    # First name, last name, role, phone.
    person: tuple[str, str, str, str]
    city: str
    kind: CustomerKind = COMPANY
    nip: str = ""
    source: CustomerSource = FROM_PHONE
    how_to_talk: str = ""
    # Another customer from this list, already added.
    payer: str = ""
    second_person: tuple[str, str, str, str] | None = None


CUSTOMERS = (
    PracticeCustomer(
        name="Pensjonat Zielone Okno",
        lines=(FIRM, INSTALL, SOFT),
        nip="0001012034",
        person=("Bogna", "Zielonka", "właścicielka", "600 000 011"),
        second_person=("Tadeusz", "Zielonka", "sprawy techniczne", "600 000 012"),
        city="Rabka-Zdrój",
        source=REFERRED,
        how_to_talk="Najlepiej dzwonić po 13, rano jest przy śniadaniach.",
    ),
    # Two names that differ by the ending: the bar has to show both.
    PracticeCustomer(
        name="Pensjonat Pod Modrzewiem",
        lines=(INSTALL, SHOP),
        nip="0001113203",
        person=("Kinga", "Modrzewska", "właścicielka", "600 000 013"),
        city="Rabka-Zdrój",
    ),
    PracticeCustomer(
        name="Pensjonat Pod Modrzewiami",
        lines=(INSTALL, SHOP),
        nip="0001214370",
        person=("Leon", "Borowy", "kierownik", "600 000 014"),
        city="Zakopane",
        source=FROM_SHOP,
        how_to_talk="Łatwo pomylić z Pensjonatem Pod Modrzewiem w Rabce.",
    ),
    PracticeCustomer(
        name="Piekarnia Złoty Rogal",
        lines=(FIRM, INSTALL),
        nip="0001416719",
        person=("Ryszard", "Mączka", "właściciel", "600 000 015"),
        second_person=("Izabela", "Mączka", "biuro", "600 000 016"),
        city="Mszana Dolna",
        how_to_talk="Pan Ryszard kończy pracę o 11.",
    ),
    PracticeCustomer(
        name="Gabinet Stomatologiczny Biały Ząbek",
        lines=(FIRM, SOFT),
        nip="0001517886",
        person=("Ewelina", "Kłos", "rejestracja", "600 000 017"),
        city="Nowy Targ",
        source=FROM_WEBSITE,
    ),
    PracticeCustomer(
        name="Warsztat Samochodowy Szósty Bieg",
        lines=(FIRM,),
        nip="0001619055",
        person=("Adam", "Zębatka", "właściciel", "600 000 018"),
        city="Jordanów",
    ),
    # The same company added for the second time: one NIP and one phone.
    PracticeCustomer(
        name="Szósty Bieg Adam Zębatka",
        lines=(FIRM, SHOP),
        nip="0001619055",
        person=("Adam", "Zębatka", "", "600 000 018"),
        city="Jordanów",
        source=FROM_SHOP,
    ),
    # Every word has a Polish letter.
    PracticeCustomer(
        name="Księgarnia Żółta Ćma",
        lines=(FIRM, SHOP),
        nip="0001720222",
        person=("Jagoda", "Śliwa", "właścicielka", "600 000 019"),
        city="Nowy Targ",
    ),
    PracticeCustomer(
        name="Apteka Rumiankowa",
        lines=(FIRM,),
        nip="0001922569",
        person=("Dorota", "Lipowa", "kierowniczka", "600 000 020"),
        city="Rabka-Zdrój",
        source=REFERRED,
    ),
    PracticeCustomer(
        name="Restauracja Łyżka i Widelec",
        lines=(FIRM, INSTALL),
        nip="0002023732",
        person=("Igor", "Rosół", "menedżer", "600 000 021"),
        city="Zakopane",
    ),
    PracticeCustomer(
        name="Hurtownia Budowlana Równa Ściana sp. z o.o.",
        lines=(FIRM, INSTALL, SOFT),
        nip="0002124901",
        person=("Grzegorz", "Poziomy", "kierownik magazynu", "600 000 022"),
        second_person=("Alicja", "Pion", "księgowość", "600 000 023"),
        city="Nowy Targ",
        source=REFERRED,
        how_to_talk="Faktury ustalamy z panią Alicją, resztę z panem Grzegorzem.",
    ),
    PracticeCustomer(
        name="Biuro Rachunkowe Cztery Kolumny",
        lines=(FIRM,),
        nip="0002226079",
        person=("Renata", "Saldo", "właścicielka", "600 000 024"),
        city="Rabka-Zdrój",
        how_to_talk="Do 25. dnia miesiąca nie ma czasu, lepiej napisać.",
    ),
    PracticeCustomer(
        name="Gmina Zmyślona",
        lines=(FIRM, INSTALL),
        kind=INSTITUTION,
        nip="0002327248",
        person=("Stanisław", "Pieczęć", "informatyk", "600 000 025"),
        city="Zmyślona",
    ),
    # Without its own NIP: the commune pays, so the case stops before the offer.
    PracticeCustomer(
        name="Szkoła Podstawowa w Zmyślonej",
        lines=(FIRM,),
        kind=INSTITUTION,
        person=("Beata", "Kreda", "dyrektorka", "600 000 026"),
        city="Zmyślona",
        payer="Gmina Zmyślona",
    ),
    PracticeCustomer(
        name="Biblioteka Publiczna w Zmyślonej",
        lines=(SOFT,),
        kind=INSTITUTION,
        nip="0002428417",
        person=("Wanda", "Zakładka", "dyrektorka", "600 000 027"),
        city="Zmyślona",
    ),
    PracticeCustomer(
        name="Przedszkole Pod Zielonym Parasolem",
        lines=(FIRM,),
        kind=INSTITUTION,
        nip="0002529584",
        person=("Natalia", "Klocek", "dyrektorka", "600 000 028"),
        city="Mszana Dolna",
    ),
    PracticeCustomer(
        name="Kwiaciarnia Niebieski Mak",
        lines=(SOFT, SHOP),
        nip="0002630751",
        person=("Róża", "Doniczka", "właścicielka", "600 000 029"),
        city="Zakopane",
        source=FROM_WEBSITE,
    ),
    PracticeCustomer(
        name="Salon Fryzjerski Krótko i Prosto",
        lines=(FIRM, SHOP),
        nip="0002731920",
        person=("Sandra", "Grzywka", "właścicielka", "600 000 030"),
        city="Rabka-Zdrój",
    ),
    PracticeCustomer(
        name="Stacja Narciarska Dziewiąty Zjazd",
        lines=(FIRM, INSTALL),
        nip="0002833098",
        person=("Jędrzej", "Muldowy", "kierownik", "600 000 031"),
        city="Zakopane",
        how_to_talk="W sezonie odbiera dopiero po 17.",
    ),
    PracticeCustomer(
        name="Cukiernia Trzy Bezy",
        lines=(FIRM, SOFT),
        nip="0002934267",
        person=("Malwina", "Krem", "właścicielka", "600 000 032"),
        city="Nowy Targ",
        source=REFERRED,
    ),
    PracticeCustomer(
        name="Auto Części Czwarte Koło",
        lines=(FIRM,),
        nip="0003035430",
        person=("Dariusz", "Zapas", "właściciel", "600 000 033"),
        city="Jordanów",
    ),
    PracticeCustomer(
        name="Tartak Dwie Deski",
        lines=(INSTALL,),
        nip="0003237777",
        person=("Czesław", "Sęk", "właściciel", "600 000 034"),
        city="Jordanów",
        how_to_talk="Na placu jest głośno, lepiej wysłać SMS.",
    ),
    PracticeCustomer(
        name="Siłownia Ciężka Sztanga",
        lines=(FIRM, INSTALL),
        nip="0003338946",
        person=("Patryk", "Gryf", "właściciel", "600 000 035"),
        city="Rabka-Zdrój",
        source=FROM_WEBSITE,
    ),
    PracticeCustomer(
        name="Sklep Spożywczy Pełny Koszyk",
        lines=(FIRM, INSTALL),
        nip="0003440113",
        person=("Lucyna", "Waga", "właścicielka", "600 000 036"),
        city="Mszana Dolna",
    ),
    PracticeCustomer(
        name="Kancelaria Paragraf i Spółka",
        lines=(FIRM,),
        nip="0003541280",
        person=("Konrad", "Kodeks", "wspólnik", "600 000 037"),
        city="Nowy Targ",
        how_to_talk="Ustalenia zawsze potwierdzamy mailem.",
    ),
    PracticeCustomer(
        name="Lecznica Zwierząt Mokry Nos",
        lines=(FIRM,),
        nip="0003743629",
        person=("Aneta", "Smycz", "właścicielka", "600 000 038"),
        city="Rabka-Zdrój",
    ),
    PracticeCustomer(
        name="Camping Siedem Namiotów",
        lines=(FIRM,),
        nip="0003844796",
        person=("Błażej", "Śledź", "właściciel", "600 000 039"),
        city="Zakopane",
    ),
    PracticeCustomer(
        name="Transport Szybkie Kółko",
        lines=(FIRM, SOFT),
        nip="0003945965",
        person=("Mirosław", "Naczepa", "właściciel", "600 000 040"),
        city="Nowy Targ",
    ),
    PracticeCustomer(
        name="Barbara Wymyślona",
        lines=(SHOP,),
        kind=PERSON,
        person=("Barbara", "Wymyślona", "", "600 000 041"),
        city="Rabka-Zdrój",
        source=FROM_SHOP,
    ),
    PracticeCustomer(
        name="Zenon Nieistny",
        lines=(SHOP,),
        kind=PERSON,
        person=("Zenon", "Nieistny", "", "600 000 042"),
        city="Zakopane",
        source=FROM_SHOP,
    ),
    PracticeCustomer(
        name="Grażyna Próbkowska",
        lines=(SHOP,),
        kind=PERSON,
        person=("Grażyna", "Próbkowska", "", "600 000 043"),
        city="Rabka-Zdrój",
        source=FROM_SHOP,
    ),
    PracticeCustomer(
        name="Łucja Źdźbło",
        lines=(INSTALL,),
        kind=PERSON,
        person=("Łucja", "Źdźbło", "", "600 000 044"),
        city="Mszana Dolna",
        source=REFERRED,
    ),
    PracticeCustomer(
        name="Marek Makieta",
        lines=(SHOP,),
        kind=PERSON,
        person=("Marek", "Makieta", "", "600 000 045"),
        city="Zakopane",
        source=FROM_SHOP,
    ),
    PracticeCustomer(
        name="Halina Fikcyjna",
        lines=(SHOP,),
        kind=PERSON,
        person=("Halina", "Fikcyjna", "", "600 000 046"),
        city="Rabka-Zdrój",
        source=FROM_SHOP,
        how_to_talk="Mówić wolno i wyraźnie, bez skrótów.",
    ),
)
