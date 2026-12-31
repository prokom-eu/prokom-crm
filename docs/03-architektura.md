# 03. Architektura

Jedno repozytorium, jedna baza, jedna aplikacja Django z API i jedna aplikacja Next.js z dwoma wejściami: panel dla zespołu i Strefa dla klientów. Ten sam kod działa jako kilka procesów. Uzasadnienie i odrzucone opcje: ADR 0001.

## 1. Układ repozytorium

```
prokom-crm/
├─ CLAUDE.md · START-TUTAJ.md · README.md · Makefile
├─ .claude/            ustawienia, hooki, reguły, skille i agenci Claude Code
├─ .github/            CI, szablon PR, Dependabot
├─ backend/
│  ├─ config/          settings/{base,dev,test,prod}.py · urls.py · container.py · celery.py
│  ├─ core/            rdzeń: auth, permissions, events, actions, dataclass, modules,
│  │                   calendar, notifications, files, search, domain/{money,errors,ids}.py
│  ├─ apps/            klocki: customers, cases, tasks, capture, today, catalog, offers,
│  │                   bridge, ai_gateway (później: suppliers, timesheets, mail, portal…)
│  └─ tests/           architecture/ (granice) · fundamentals/ (dziesięć testów fundamentu)
├─ frontend/
│  ├─ src/app/(zespol)/    układ główny zespołu: (panel)/ ekrany, (wejscie)/ logowanie
│  ├─ src/app/(strefa)/    osobny układ główny: ekrany klienta i strony z linku
│  ├─ src/features/        funkcje: components, hooks, lib, api.ts, __tests__
│  ├─ src/shared/          ui/, api/ (generowane), format.ts
│  └─ e2e/                 Playwright
├─ agent/              program w firmie: czyta Subiekta i SeKaFi, wysyła do CRM
├─ asystent/           usługa AI (FastAPI); powstaje po fali 1
├─ shared/             openapi.yaml (kontrakt API) · test-vectors/
├─ infra/              compose.dev.yml · github/ · claude/
├─ scripts/            narzędzia Node: scalanie, pomiar CI, zakres zmian
├─ spikes/             kod prób technicznych (nie produkcyjny)
├─ prompty/            polecenia startowe dla sesji Claude Code
└─ docs/
```

## 2. Budowa klocka

| Warstwa | Katalog | Co zawiera | Od czego zależy |
|---|---|---|---|
| Domena | `domain/` | reguły firmy: zysk, zatwierdzenie i zamrożenie oferty, pilność sprawy | od niczego: czysty Python i `core.domain` |
| Przypadki użycia | `application/` | `commands.py` (zapis), `queries.py` (odczyt), `reactions.py` (reakcje na zdarzenia), `dto.py`, `events.py`, `ports.py` | od domeny i portów |
| Modele | `models.py` | tabele klocka (ORM) | od domeny |
| Adaptery | `infrastructure/` | baza, PDF, GUS, poczta, pliki, AI | implementują porty |
| Wejścia | `api/`, `tasks.py` | cienkie widoki DRF i zadania Celery | wołają przypadki użycia |

Zależności idą tylko do środka. Wymiana dostawcy poczty albo programu sprzedażowego to nowy adapter, a nie zmiana reguł.

Pełne warstwy dostają klocki z prawdziwymi regułami: oferty, sprawy, zatwierdzanie, czas pracy. Proste słowniki i ustawienia zostają zwykłym Django (model, serializer, widok). Abstrakcję dodajemy, gdy jest drugi powód zmiany albo granica z zewnętrznym systemem.

## 3. Zasady łączenia klocków

1. Rdzeń daje wspólne mechanizmy. **Rdzeń nie importuje żadnego klocka.**
2. Klocek ma własne tabele. Inny klocek importuje z niego wyłącznie `apps.<klocek>.application` (funkcje, DTO, definicje zdarzeń). Nigdy `models`, `domain`, `infrastructure` ani `api`.
3. Klocek ogłasza zdarzenia, np. `offer.accepted`. Inne klocki na nie reagują, a oferta o nich nie wie.
4. Między klockami nie ma kluczy obcych do cudzych tabel poza `Customer` i `StaffUser`. Resztę łączy `ObjectRef` (typ i identyfikator).
5. Każdy klocek rejestruje w rdzeniu: uprawnienia, pozycję menu, przełącznik modułu, kafelki pulpitu i funkcję wyszukiwania.

Pilnują tego:

| Reguła | Narzędzie |
|---|---|
| adapter (`infrastructure`) importuje tylko `config.container`, a kontener tylko warstwa `application`; dotyczy każdego pliku, także spoza warstw, w klockach i w modułach rdzenia (`core/auth/application`) | test `backend/tests/architecture/test_app_boundaries.py` |
| domena bez Django, DRF, Celery, httpx | import-linter, kontrakt `domain-is-pure` |
| kierunek warstw w klocku | import-linter, kontrakt `layers` |
| rdzeń nie zna klocków | import-linter, kontrakt `core-knows-no-app` |
| klocek sięga do innego tylko przez `application` | test w `backend/tests/architecture/` (analiza importów) |
| adaptery tylko przez `config/container.py` | import-linter, kontrakt `infrastructure-via-container` |
| każdy kontrakt naprawdę łapie naruszenie | test, który podkłada zły import i oczekuje błędu |

## 4. Czynność (przypadek użycia z zapisem)

Każda zmiana danych to jedna funkcja w `application/commands.py`. Tej samej funkcji używa ekran, zadanie w tle i AI. Szczegóły: `05-rdzen.md` §4, ADR 0002.

```python
# szkic, nie gotowy kod
@command(
    name="cases.assign",
    description="Przypisuje sprawę do osoby",
    permission="cases.edit",
    emits="case.assigned",
    idempotent=False,
    human_only=True,
)
def assign_case(ctx: Context, *, case_id: UUID, owner_id: UUID) -> None:
    case = repo.get(case_id)
    ctx.require_object(case)                 # prawo do tego konkretnego rekordu
    before = case.owner_id
    case.assign(owner_id, at=ctx.clock.now())
    repo.save(case)
    ctx.record("case.assigned", subject=case.ref, before={"owner": before}, after={"owner": owner_id})
```

Dekorator `@command` otwiera transakcję, sprawdza uprawnienie, obsługuje klucz idempotencji i pilnuje, żeby czynność zapisała zadeklarowane zdarzenie. Rejestr czynności jest listą tego, co system potrafi: korzystają z niego propozycje i testy fundamentu.

Odczyt to funkcje w `application/queries.py`. Zwracają DTO, nie modele, i same dbają o `select_related` i `prefetch_related`.

## 5. Zdarzenia

- Zdarzenie zapisuje się w tabeli rdzenia w tej samej transakcji co zmiana. Wpisów nie poprawiamy i nie usuwamy.
- Razem ze zdarzeniem, w tej samej transakcji, powstaje po jednym wierszu doręczenia (`EventDelivery`) na odbiorcę. Po zatwierdzeniu zlecamy zadanie doręczenia, a harmonogram co minutę doręcza to, co zostało. Zlecenie jest jedno na transakcję i nie niesie danych zdarzenia. Jeden przebieg trwa do 50 sekund, reszta czeka na następny. Martwa kolejka nie psuje więc czynności ani nie gubi zdarzenia, a żądanie czeka na nią najwyżej około dwóch sekund. Udane doręczenie usuwa wiersz.
- Nie ma wskaźnika „dokąd przeczytałem”: dłuższa transakcja mogłaby zapisać starsze zdarzenie, gdy wskaźnik jest już dalej, i nikt by go nie zobaczył.
- Każda reakcja działa we własnej transakcji. Błąd jednego odbiorcy nie zatrzymuje innych i nie cofa zmiany. Kolejne próby są coraz rzadsze (od minuty do 6 godzin) i nigdy się nie kończą; każda nieudana jest w logu (`event_delivery_failed`: odbiorca, rodzaj i miejsce błędu, bez treści).
- Doręczenie jest co najmniej raz i bez gwarancji kolejności, więc każda reakcja musi znieść powtórzenie. Reakcja, która coś zmienia, wywołuje czynność z kontekstem `Context.for_reaction(...)`: klucz pochodzi ze zdarzenia, a numer łączący zostaje ten sam. Wyjątkiem jest powiadomienie: `notify` nie jest czynnością, bo wynika ze zdarzenia, które już jest w dzienniku. Automat nazywa się tak jak odbiorca i ma tylko prawa z `granted`. Jeden klucz to jedno wywołanie danej czynności na zdarzenie i odbiorcę. Reakcje są tylko w `application/reactions.py`; ten plik nie importuje żadnych modeli, a `for_reaction` nie wolno wywołać nigdzie indziej (test architektury). Test nie zobaczy zmiany ukrytej w funkcji pomocniczej, więc pilnuje tego przegląd.
- Powtarzany jest tylko zapis w bazie. Praca zlecona z reakcji przez `on_commit` (mail, PDF) biegnie już po doręczeniu, więc potrzebuje własnego trwałego stanu, np. wiersza „do wysłania”.
- Reakcja nie może wywołać czynności, która zapisuje zdarzenie, na które ta reakcja czeka: nigdy by się nie skończyła.
- Odbiorcę deklaruje klocek w `application/reactions.py` dekoratorem `@subscriber(nazwa, events={...})`. Nowy odbiorca dostaje zdarzenia od chwili wdrożenia, starszych nie. Zmiana nazwy odbiorcy to nowy odbiorca, a czekające wiersze starego trzeba przenieść albo usunąć migracją.

```python
# apps/cases/application/reactions.py, szkic
@subscriber("cases.follow_offer", events={"offer.version.sent"})
def follow_offer(event: RecordedEvent, clock: Clock) -> None:
    ctx = Context.for_reaction(event, granted={"cases.plan"}, clock=clock)
    plan_follow_up(ctx, offer_id=event.subject.id)
```
- Z tego samego zapisu powstaje oś czasu klienta, przypomnienia, raporty i wiedza Asystenta.

Do fali 2 reakcje na zdarzenia to zwykłe funkcje w kodzie klocka. Silnik reguł ustawianych na ekranie powstaje w fali 2.

## 6. API

| Obszar | Ścieżka | Kto | Uwierzytelnienie |
|---|---|---|---|
| Panel | `/api/v1/…` | pracownicy | sesja i CSRF, drugi składnik |
| Strefa i linki | `/api/public/v1/…` | klienci | osobna sesja klienta albo token linku |
| Program w firmie | `/api/bridge/v1/…` | usługa w firmie | token usługi, tylko zapis paczek |
| Agenci AI | `/api/agent/v1/…` | konta agentów | po fali 1 |

Zasady:

- Kontrakt opisuje `shared/openapi.yaml`, generowany przez drf-spectacular i trzymany w repozytorium. Typy TypeScript powstają z niego poleceniem `pnpm gen:api` i nie są commitowane (ADR 0004).
- Błędy w formacie Problem Details (`application/problem+json`): `type`, `title`, `status`, `code`, a dla formularzy `errors` z nazwami pól; pole zagnieżdżone ma nazwę z kropkami, np. `card.lines.0`. Słabe hasło ma jeszcze `reasons`, a przekroczony limit prób `retry_after`. Mapowanie w jednym handlerze (`core/api/problems.py`): klocek rejestruje wygląd swojego błędu przez `register_problem`, a dane błędu wychodzą na zewnątrz tylko wtedy, gdy je tam wymieni.
- Pieniądze jako napisy z dwoma miejscami i walutą: `{"net": "1849.00", "currency": "PLN"}`. Nigdy liczby zmiennoprzecinkowe.
- Daty w ISO 8601 ze strefą. Prezentacja w strefie Europe/Warsaw po stronie ekranu.
- `POST`, który tworzy rekord albo coś wysyła, przyjmuje nagłówek `Idempotency-Key`.
- Edycja obiektów, nad którymi pracują dwie osoby (oferta, sprawa), wymaga pola `version`. Niezgodność daje 409 z aktualnym stanem.
- Listy stronicowane kursorem, filtry i sortowanie z jawnej listy dozwolonych pól.
- Każdy endpoint deklaruje uprawnienie. Brak deklaracji to błąd testu architektury.
- Wyjścia dla klienta mają osobne serializery (`api/public_serializers.py`) z jawną listą pól.

## 7. Frontend

- Next.js (App Router), TypeScript strict, Tailwind, komponenty własne w `src/shared/ui` na bazie shadcn/ui.
- Przeglądarka woła zawsze ten sam adres co strona (`/api/…`). W pracy lokalnej Next przekazuje te żądania do Django, na serwerze robi to Nginx. Nie ma CORS, a ciasteczko sesji jest `HttpOnly` i `SameSite=Lax`.
- Każda strona dostaje w `src/proxy.ts` politykę CSP z nowym kodem jednorazowym: działa tylko skrypt z naszego adresu albo z tym kodem. Style w treści strony są dozwolone, bo wpisują je okna Radix i paski postępu.
- Zespół i Strefa mają osobne układy główne, więc klient nie dostaje kodu panelu ani ustawień pracownika. Reguła lint `zones/only-from` (`frontend/eslint/zones.mjs`) sprawdza cel importu, a nie jego zapis. Ta sama reguła nie pozwala stronie panelu czytać danych na serwerze, bo układ z logowaniem da się pominąć w żądaniu.
- Panel to aplikacja za logowaniem: strony w `(panel)` są cienkie, dane pobiera TanStack Query. Strony klienta z linku renderuje serwer, bo mają działać szybko na telefonie.
- Frontend nie liczy pieniędzy (ADR 0003). Podgląd sum w edytorze oferty to odpowiedź serwera na próbne przeliczenie.
- Na telefonie panel działa jako strona instalowana jak aplikacja (PWA). Szybki zapis ma kolejkę na czas braku zasięgu. Osobna aplikacja mobilna (Expo) to decyzja po próbie po fali 1A.
- Wygląd i komponenty: `17-wyglad.md`.

## 8. Procesy

| Proces | Za co odpowiada | Od kiedy |
|---|---|---|
| Ekrany | Next.js: panel i Strefa | fala 0 |
| API | Django: reguły, uprawnienia, dane | fala 0 |
| Zadania | Celery i Redis: PDF, importy, GUS, przypomnienia, doręczanie zdarzeń | fala 0 |
| Harmonogram | Celery beat: jeden proces, zleca zadania okresowe (doręczanie co minutę) | fala 0 |
| Program w firmie | odczyt Subiekta i SeKaFi; stoi w firmie i sam łączy się z CRM | fala 0 (szkielet), fala 1A (dane) |
| Na żywo | Django Channels: obecność, nowe maile, rozmowy | fala 2 |
| Poczta | odbiór i wysyłka ze skrzynek | fala 2 |
| Asystent | osobna usługa AI, korzysta z API jak pracownik | po fali 1 |

Klocek wydzielamy do osobnego serwisu tylko wtedy, gdy musi działać w innym miejscu lub języku, zużywa zasoby mimo osobnego procesu, wymaga osobnej izolacji danych albo rozwija go osobny zespół.

## 9. Świat zewnętrzny

Każdy zewnętrzny system ma port (`typing.Protocol` w `application/ports.py`), adapter w `infrastructure/` i atrapę do testów. Składa je `config/container.py` na podstawie ustawień. Lista portów i atrap: `08-integracje.md` i `11-strategia-testow.md`.

## 10. Pliki, wyszukiwanie, ustawienia

- Pliki: port `FileStorage`. Lokalnie katalog poza repozytorium, na serwerze magazyn plików w UE. Pobranie zawsze po sprawdzeniu uprawnień: lokalnie treść oddaje samo API, a z magazynu w UE prowadzi krótko ważny adres.
- Wyszukiwanie: PostgreSQL z `pg_trgm` i `unaccent` (literówki i polskie znaki). Każdy klocek rejestruje własną funkcję wyszukiwania, a rdzeń składa wyniki i filtruje je uprawnieniami.
- Ustawienia: `config/settings/test.py` nie wymaga żadnego pliku `.env`. Wartości lokalne i produkcyjne przychodzą ze środowiska.

## 11. Czego świadomie nie ma

Mikroserwisów, Kafki i RabbitMQ, Elasticsearch, MongoDB, osobnej bazy wektorowej, Kubernetes, GraphQL, własnej platformy agentów. Powody: ADR 0001 i `prywatne/zrodla/plan-calosci-v1.8.md`.
