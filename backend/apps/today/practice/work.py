"""Made-up tasks, promises, comments and drafts around the practice cases."""

from dataclasses import dataclass

from apps.today.practice.cases import BOSS, SELLER
from apps.today.practice.moments import When, days_ago, in_days, in_minutes, minutes_ago
from core.permissions.roles import Role


@dataclass(frozen=True, slots=True, kw_only=True)
class PracticeTask:
    title: str
    who: Role
    added: When
    due: When
    # Somebody else than `who` when the work has been given to a colleague.
    added_by: Role | None = None
    # A title of a case, or a name of a customer, or nothing.
    case: str = ""
    customer: str = ""
    done: When | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class PracticePromise:
    text: str
    who: Role
    given: When
    due: When
    case: str = ""
    customer: str = ""
    kept: When | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class PracticeComment:
    case: str
    who: Role
    at: When
    text: str
    # The other person gets a message about it.
    is_for_colleague: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class PracticeDraft:
    author: Role
    written: When
    text: str = ""
    phone: str = ""
    waits_today: bool = False
    is_handed_over: bool = False
    # Filled in for a draft that nobody has to finish any more.
    rejected: str = ""


TASKS = (
    PracticeTask(
        title="Odesłać uszkodzony terminal do serwisu",
        who=SELLER,
        added=days_ago(4, 9),
        due=days_ago(1, 12),
    ),
    PracticeTask(
        title="Zamówić przewody do montażu na placu",
        who=SELLER,
        added=days_ago(2, 9),
        due=in_minutes(150),
        case="Kamery na placu tartaku",
    ),
    PracticeTask(
        title="Przygotować dwa telefony do wydania",
        who=SELLER,
        added=days_ago(1, 10),
        due=in_minutes(260),
        case="Dwa telefony z etui i szkłem",
    ),
    PracticeTask(
        title="Sprawdzić, czy kasa zastępcza działa",
        who=SELLER,
        added_by=BOSS,
        added=days_ago(1, 15, 40),
        due=in_minutes(45),
        case="Wymiana kas w trzech punktach",
    ),
    PracticeTask(
        title="Zapytać o drugi zestaw kluczy do magazynu",
        who=SELLER,
        added=days_ago(1, 11),
        due=in_days(1, 14),
        case="Alarm i czujki w magazynie",
    ),
    PracticeTask(
        title="Wysłać życzenia i nowy cennik",
        who=SELLER,
        added=days_ago(3, 12),
        due=in_days(4, 12),
        customer="Księgarnia Żółta Ćma",
    ),
    PracticeTask(
        title="Uporządkować półkę z zasilaczami",
        who=SELLER,
        added=days_ago(5, 16),
        due=in_days(6, 15),
    ),
    PracticeTask(
        title="Spisać numery seryjne terminali",
        who=SELLER,
        added=days_ago(1, 9),
        due=in_minutes(30),
        case="Terminale płatnicze do nowego salonu",
        done=minutes_ago(25),
    ),
    PracticeTask(
        title="Oddać pożyczony miernik",
        who=SELLER,
        added=days_ago(2, 14),
        due=in_minutes(30),
        done=minutes_ago(70),
    ),
    PracticeTask(
        title="Podpisać umowę na prąd w sklepie",
        who=BOSS,
        added=days_ago(6, 10),
        due=days_ago(1, 16),
    ),
    PracticeTask(
        title="Policzyć koszt wagi u dwóch dostawców",
        who=BOSS,
        added=days_ago(1, 12),
        due=in_minutes(210),
        case="Kasy i waga do nowej cukierni",
    ),
    PracticeTask(
        title="Przejrzeć tekst zapowiedzi",
        who=BOSS,
        added_by=SELLER,
        added=days_ago(1, 14),
        due=in_minutes(100),
        case="Nowa centrala telefoniczna",
    ),
    PracticeTask(
        title="Zebrać zdjęcia pokoi",
        who=BOSS,
        added=days_ago(4, 11),
        due=in_days(1, 10),
        case="Strona z rezerwacją pokoi",
    ),
    PracticeTask(
        title="Ustalić urlopy na przyszły miesiąc",
        who=BOSS,
        added=days_ago(3, 10),
        due=in_days(5, 12),
    ),
    PracticeTask(
        title="Odebrać paczkę z tabletami",
        who=BOSS,
        added=days_ago(2, 10),
        due=in_minutes(30),
        case="Tablety do sali przedszkolnej",
        done=minutes_ago(35),
    ),
)

PROMISES = (
    PracticePromise(
        text="Oddzwonimy z ceną transportu bramek",
        who=SELLER,
        given=days_ago(3, 11),
        due=days_ago(1, 15),
        case="Bramki wejściowe na karnety",
    ),
    PracticePromise(
        text="Prześlemy zdjęcia podobnej realizacji",
        who=BOSS,
        given=days_ago(4, 10),
        due=days_ago(1, 11),
        case="Nagłośnienie i kamery w siłowni",
    ),
    PracticePromise(
        text="Damy znać, czy zdążymy przed weekendem",
        who=SELLER,
        given=days_ago(1, 12, 30),
        due=in_minutes(130),
        case="Wymiana kas w trzech punktach",
    ),
    PracticePromise(
        text="Podamy termin szkolenia",
        who=BOSS,
        given=days_ago(1, 13),
        due=in_minutes(170),
        case="Program magazynowy dla hurtowni",
    ),
    PracticePromise(
        text="Zadzwonimy, gdy przyjdzie płyta główna",
        who=SELLER,
        given=days_ago(3, 12),
        due=in_days(1, 15),
        case="Komputer do obróbki zdjęć",
    ),
    PracticePromise(
        text="Sprawdzimy, czy czytnik kodów da się naprawić",
        who=SELLER,
        given=days_ago(2, 10),
        due=in_days(2, 12),
        customer="Księgarnia Żółta Ćma",
    ),
    PracticePromise(
        text="Wyślemy umowę do przeczytania",
        who=SELLER,
        given=days_ago(12, 10),
        due=days_ago(10, 12),
        case="Opieka informatyczna dla kancelarii",
        kept=days_ago(11, 9),
    ),
    PracticePromise(
        text="Oddzwonimy przed południem",
        who=BOSS,
        given=days_ago(1, 16),
        due=in_minutes(40),
        customer="Lecznica Zwierząt Mokry Nos",
        kept=minutes_ago(15),
    ),
)

COMMENTS = (
    PracticeComment(
        case="Wymiana kas w trzech punktach",
        who=SELLER,
        at=days_ago(2, 10),
        text="Pan Ryszard porównuje nas z jedną firmą. Różnica to około 400 zł na całości.",
    ),
    PracticeComment(
        case="Wymiana kas w trzech punktach",
        who=BOSS,
        at=days_ago(1, 15, 30),
        text="Nie schodź z ceny. Zaproponuj wymianę w niedzielę i kasę zastępczą na tydzień.",
        is_for_colleague=True,
    ),
    PracticeComment(
        case="Monitoring parkingu i wjazdu",
        who=SELLER,
        at=days_ago(3, 14),
        text="Na wizji: słup przy wjeździe ma prąd, kabel do recepcji trzeba poprowadzić strychem.",
    ),
    PracticeComment(
        case="Monitoring parkingu i wjazdu",
        who=SELLER,
        at=days_ago(1, 16),
        text="Klientka pyta, czy kamera otworzy szlaban po tablicy. Czy robiliśmy już coś takiego?",
        is_for_colleague=True,
    ),
    PracticeComment(
        case="Serwer i kopie zapasowe w biurze",
        who=SELLER,
        at=days_ago(2, 13),
        text="Prosi o drugi dysk w cenie. Dopisuję jako osobną pozycję.",
    ),
    PracticeComment(
        case="Kamery na placu tartaku",
        who=BOSS,
        at=days_ago(1, 9, 30),
        text="Na placu zawsze w kasku. Wjazd od strony torów, brama główna jest w remoncie.",
        is_for_colleague=True,
    ),
    PracticeComment(
        case="Strona z rezerwacją pokoi",
        who=BOSS,
        at=days_ago(2, 11),
        text="Zaliczka wpłynęła. Zdjęcia pokoi mają być do końca tygodnia.",
    ),
    PracticeComment(
        case="Tonery i serwis drukarek dla szkoły",
        who=SELLER,
        at=days_ago(1, 10, 15),
        text="Szkoła nie ma własnego NIP, płaci gmina. Czekam na dane od sekretariatu.",
    ),
    PracticeComment(
        case="Alarm i czujki w magazynie",
        who=SELLER,
        at=days_ago(4, 12),
        text="Protokół podpisany. Zostało przekazać kody i pokazać, jak uzbroić samo biuro.",
    ),
    PracticeComment(
        case="Telefony firmowe dla sprzedawców",
        who=SELLER,
        at=days_ago(2, 15),
        text="Trzeci telefon bez odpowiedzi. Jutro zamykam, wrócimy po ich inwentaryzacji.",
    ),
)

DRAFTS = (
    PracticeDraft(
        author=SELLER,
        written=minutes_ago(95),
        text="Pani z apteki, druga drukarka drukuje puste paragony. Prosi o telefon jeszcze dziś",
        phone="600 000 020",
        waits_today=True,
    ),
    PracticeDraft(
        author=SELLER,
        written=minutes_ago(30),
        text="Pan spod Nowego Targu, kamera do obory, chce podgląd w telefonie",
        phone="600 000 061",
    ),
    # Only a number: nobody knows yet what this person wants.
    PracticeDraft(author=SELLER, written=days_ago(1, 16, 10), phone="600 000 062"),
    # Written with a NIP of a customer that we already have.
    PracticeDraft(
        author=SELLER,
        written=days_ago(2, 12, 45),
        text="Czwarte Koło, NIP 000-303-54-30, pyta o skaner do faktur",
    ),
    # Nobody has finished it for more than three days, so the owner of the system sees it too.
    PracticeDraft(
        author=SELLER,
        written=days_ago(5, 11, 20),
        text="Hotel przy obwodnicy, wymiana telefonów w recepcji, odezwać się po świętach",
        phone="600 000 063",
    ),
    PracticeDraft(
        author=BOSS,
        written=minutes_ago(130),
        text="Pan Jędrzej ze stacji narciarskiej: bramka przy orczyku nie czyta karnetów",
        phone="600 000 031",
        waits_today=True,
        is_handed_over=True,
    ),
    PracticeDraft(
        author=BOSS,
        written=minutes_ago(55),
        text="Spotkany na stacji paliw, remontuje dom, alarm i trzy kamery, wiosną",
        phone="600 000 064",
        waits_today=True,
    ),
    PracticeDraft(
        author=BOSS,
        written=days_ago(1, 14, 35),
        text="Klub sportowy szuka tablicy wyników na halę, budżet z dotacji",
    ),
    PracticeDraft(
        author=BOSS,
        written=days_ago(1, 17, 50),
        text="Sąsiadka pana Czesława, internet na wsi, światłowodu nie ma",
        phone="600 000 065",
    ),
    PracticeDraft(
        author=BOSS,
        written=days_ago(2, 18, 5),
        text="Księgowa z Czterech Kolumn poleca nas koledze, biuro na osiem osób",
        phone="600 000 066",
    ),
    PracticeDraft(
        author=BOSS,
        written=days_ago(4, 9, 40),
        text="Strona dla zespołu regionalnego, terminy koncertów i zamówienia",
        phone="600 000 067",
    ),
    PracticeDraft(
        author=SELLER,
        written=days_ago(3, 10, 5),
        text="asdf",
        rejected="zapis przez pomyłkę",
    ),
)
