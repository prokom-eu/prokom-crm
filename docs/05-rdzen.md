# 05. Rdzeń

Rdzeń (`backend/core/`) daje wspólne mechanizmy wszystkim klockom i nie zna żadnego z nich. Wszystko, co tu jest, powstaje w fali 0 i jest sprawdzane przez testy fundamentu (`backend/tests/fundamentals/`).

## 1. Konta pracowników (`core/auth`)

- `StaffUser`: logowanie e-mailem i hasłem, do tego obowiązkowy drugi składnik (aplikacja z kodami, TOTP) i kody zapasowe. Bez drugiego składnika nie ma dostępu do żadnych danych.
- Hasła: minimum 12 znaków, bez wymogu cyfr i znaków specjalnych, zapis Argon2id. Odrzucamy hasła popularne, podobne do nazwiska lub adresu i znane z wycieków. Wycieki sprawdza usługa Have I Been Pwned: dostaje pięć znaków skrótu, nigdy hasło. Gdy nie odpowiada, hasła nie da się ustawić (błąd sprawdzenia to odmowa); logowanie działa dalej.
- Kod TOTP działa raz, także ten, który potwierdził aplikację. Sekret aplikacji jest w bazie zaszyfrowany kluczem z `SECRET_KEY`. Przy wymianie `SECRET_KEY` stary klucz zostaje w `SECRET_KEY_FALLBACKS`, inaczej kody aplikacji przestają działać i trzeba je wyzerować każdej osobie. Linki do ofert dalej się wtedy otwierają, ale systemu nie da się już o nie zapytać. Każdy cel ma własny klucz szyfrowania.
- Osoba z samym hasłem nie założy drugiego składnika na koncie, które już go ma.
- Zgubiony telefon: osoba zalogowana kodem zapasowym albo właściciel systemu zeruje drugi składnik. Kończy to sesje tej osoby, a następne logowanie zakłada nowe urządzenie.
- Ostatniego aktywnego właściciela systemu nie da się wyłączyć.
- Kodów zapasowych jest dziesięć, każdy działa raz. Widać je tylko przy wydaniu, w bazie są skróty.
- Ograniczenie prób w oknie 15 minut: 6 na konto, osobno 6 na drugi składnik i 60 na adres sieciowy (biuro ma jeden wspólny adres; w IPv6 liczy się cała sieć /64). Przekroczenie blokuje na 15 minut, także z dobrym hasłem. Odpowiedź jest taka sama dla konta, którego nie ma. Cena: ktoś obcy może zablokować znane konto na kwadrans.
- Próby i zmiany dostępu zapisuje dziennik zdarzeń (§3): kto, komu, co, kiedy. Nieudana próba ma sprawcę `ANONYMOUS`, bo nikt nie potwierdził, kim jest; konto, do którego ktoś próbował wejść, jest przedmiotem zdarzenia. Pole `session_of` mówi, w czyjej otwartej sesji padła próba (puste: przed zalogowaniem). To samo konto w `session_of` i w przedmiocie może znaczyć skradzioną sesję.
- Konta pracownika się nie usuwa, tylko wyłącza: w dzienniku zostaje sam identyfikator, a imię i nazwisko jest tylko w koncie.
- Adres IP nieudanej próby jest w osobnej tabeli `LoginAddress`, bo to dana osobowa, a z dziennika niczego nie da się usunąć. Usunięcie adresu zostawia sam ślad.
- Klucz dostępu (WebAuthn: telefon, czytnik linii papilarnych, klucz USB) można dodać po pierwszym logowaniu i używać zamiast kodu. Działa tylko na adresie panelu (`PANEL_ORIGIN`), więc fałszywa strona logowania nic nie dostanie. Klucz musi sprawdzić osobę (PIN, odcisk). Zmiana adresu panelu unieważnia klucze. Najpierw zawsze zakłada się aplikację z kodami, bo z nią powstają kody zapasowe.
- Logowanie ma dwa kroki. Po haśle sesja pamięta tylko, że hasło podano (10 minut), i nie otwiera niczego. Po drugim składniku powstaje nowa sesja z nowym identyfikatorem.
- Sesja w ciasteczku `HttpOnly`, `Secure`, `SameSite=Lax`. Wygasa po czasie bezczynności z ustawienia `session.idle_minutes` (start: 120 minut, granice 15–240) i najpóźniej po 12 godzinach. Skrócenie czasu działa także na otwarte sesje. Pytanie, które serwer strony zadaje w imieniu osoby (nagłówek `X-Session-Prolong: no`), sesji nie przedłuża, bo przeglądarka nie dostałaby nowego terminu; robi to dopiero żądanie samej przeglądarki. Zmiana hasła, wyzerowanie drugiego składnika i wyłączenie konta kończą wszystkie sesje, także rozpoczęte logowania. Żądanie, które zaczęło się przed taką zmianą, dostaje odmowę (`lock_as_seen`), więc złodziej sesji nie zdąży zostawić sobie klucza ani kodów.
- Czynność wrażliwa wymaga drugiego składnika podanego w ostatnich 10 minutach (`require_confirmation`). Inaczej API odpowiada 403 z kodem `confirmation_required`, a ekran prosi o kod. Dotyczy własnego hasła, kodów zapasowych, kluczy i wyzerowania drugiego składnika, a w kolejnych krokach eksportu i zmiany dostępu.
- Ekrany: `/logowanie` (hasło, potem kod, klucz albo kod zapasowy; przy pierwszym wejściu włączenie telefonu i kody zapasowe) i `/konto` (klucze dostępu, nowe kody zapasowe, wylogowanie). Panel bez sesji prowadzi do logowania i pamięta miejsce; adres powrotu prowadzi tylko w głąb panelu. Gdy serwer strony nie wie, czy osoba jest zalogowana, pokazuje „System nie odpowiada”, a nie panel.
- Po zalogowaniu, wylogowaniu i odpowiedzi 401 strona wczytuje się od nowa (`leaveTo`), więc następna osoba przy tym komputerze nie zobaczy danych poprzedniej.
- Układ `(panel)` decyduje tylko, który ekran pokazać. Danych pilnuje API: strona nie czyta danych na serwerze, licząc na to, że układ kogoś zatrzymał.
- Każde przejście do innego ekranu pyta API o menu i o osobę. Bez tego osoba, która tylko przegląda, nie przedłużałaby sesji. Nic nie pyta w kółko, więc porzucona karta wygasa (S36).
- Otwarta karta należy do jednej osoby: gdy w drugim oknie zaloguje się ktoś inny, pierwsze wczytuje się od nowa po powrocie do niego albo przy przejściu do innego ekranu. Zapisu bez przejścia to nie zatrzyma (`90-pomysly-pozniej.md`).
- Dane osobowe nie idą w adres strony (np. `?szukaj=<telefon>`): adres zostaje w historii przeglądarki, w logach i w powrocie po zalogowaniu.
- Czynność wrażliwą na ekranie owija `useConfirmed`: gdy API odpowie `confirmation_required`, okno pyta o drugi składnik i czynność rusza jeszcze raz.
- Ochronę CSRF ma każde żądanie zapisujące, także logowanie. Token daje `GET /api/v1/auth/session`.
- Adres klienta pochodzi z nagłówka `X-Real-IP`, który ustawia nasz Nginx (`CLIENT_ADDRESS_HEADER`).
- `make seed` zakłada konta ćwiczebne, po jednym na rolę. Hasło jest jawne, więc polecenie odmawia pracy poza trybem deweloperskim i przy bazie na innym komputerze.
- `make seed` zakłada też zmyślony dzień pracy (`seed_day` w `apps/today`): klientów, sprawy na wszystkich etapach, zadania, obietnice, komentarze i szkice. Robi to czynnościami klocków jako szef i handlowiec, więc każdy rekord ma wpis w dzienniku. Terminy liczy od chwili uruchomienia. Drugie uruchomienie niczego nie dodaje ani nie odświeża: dzień starzeje się razem z bazą. Handlowiec ma włączone Biznes, Instalacje i Sklepy, a Software widzi tylko szef.
- Konta zakłada właściciel systemu. Nie ma rejestracji.
- Konta klientów (`PortalAccount`) to osobny model, osobna sesja i osobny kod logowania w klocku `portal`. Rdzeń ich nie obsługuje.
- Lista przy odejściu pracownika: wyłączenie konta przenosi jego otwarte sprawy i zadania na wskazaną osobę i zostawia zdarzenie.

## 2. Uprawnienia (`core/permissions`)

Dwa poziomy, oba sprawdzane w rdzeniu, nigdy na ekranie:

1. **Prawo do czynności**: kod `klocek.czynność`, np. `offers.send`. Klocek rejestruje swoje kody przy starcie.
2. **Prawo do rekordu**: reguła klocka, np. „sprawa mojej linii” albo „moja oferta”. Wywołuje ją `ctx.require_object(obj)`.

Role startowe to zestawy praw, a nie sztywne typy:

| Rola | Zakres |
|---|---|
| właściciel systemu | wszystko: moduły, dostępy, zatwierdzanie ofert, zastępstwo, prawo wysłania bez szefa, ustawienia |
| handlowiec i serwisant | swoje linie: klienci, sprawy, oferty z ceną zakupu i zyskiem; bez eksportu i ustawień |
| sprzedawca | Szybka oferta; cena zakupu tylko po włączeniu przełącznika |
| tylko czas pracy | własne wpisy czasu (od klocka Czas pracy) |

Przy osobie są przełączniki (`AccessSwitch`): linie, ceny zakupu, eksport, a od fali 2 skrzynki. Każda zmiana dostępu zapisuje zdarzenie. Moduł dla jednej osoby włącza `ModuleSwitch` (§6), żeby jedna rzecz nie miała dwóch przełączników.

Jak to działa w kodzie (`core/permissions`):

- Klocek rejestruje prawo przy starcie: `registry.register(Permission("offers.send", "Wysłanie oferty", {Role.SALES}))`. Podaje role inne niż właściciel systemu, bo właściciel ma wszystkie prawa.
- Prawo może wskazać przełącznik (ceny zakupu, eksport). Ustawiony przełącznik wygrywa z rolą: daje prawo albo je odbiera. Nieustawiony zostawia decyzję roli; ustawiony można usunąć. Przełącznik nie ogranicza właściciela systemu.
- O linię pyta `has_line(user, "BIZNES")`, a reguła rekordu używa `lines_switched_on(user)`.
- Regułę rekordu klocek podaje jako filtr zapytania: `record_rules.register(Case, rule)`. Ten sam filtr obsługuje listę (`visible`) i jeden rekord (`get_visible`, `require_object`). Model bez reguły jest zamknięty dla każdego. Reguła obejmuje tylko ten model: rekordy powiązane (`prefetch_related`, `values_list` przez relację) klocek filtruje osobno, przez `visible` dla ich modelu.
- Prawo do rekordu sprawdzamy przed zmianą rekordu, na stanie z bazy.
- Cudzy rekord i nieistniejący identyfikator dają tę samą odmowę.
- Wyłączone konto nie ma żadnych praw, także konto właściciela.
- Widok API deklaruje `RequirePermission` i `required_permission`. `LoggedIn` wystarcza tylko adresom z listy `OWN_ACCOUNT_ENDPOINTS` (własne konto). Pilnuje tego kontrola przy starcie (`core/api/checks.py`).
- Program wchodzi tylko pod adresy z listy `MACHINE_ENDPOINTS`, z tokenem w nagłówku (`core/api/machines.py`). Klocek mówi jedynie, czyj to token (`machine_with`). Program nigdy nie staje się osobą: `request.user` jest pusty, więc adresy dla ludzi go odrzucają, a adres dla programów odrzuca każdą osobę, także właściciela. Czynności woła przez `Context.for_service(...)` z prawami wymienionymi w kodzie; wolno to tylko w `api/machine_views.py`.
- Kto może użyć którego punktu API, mówi tabela w `backend/tests/security/test_role_endpoint_table.py`. Nowy punkt bez wiersza zatrzymuje CI.
- Dostępami, kontami i drugim składnikiem innych osób zarządza prawo `access.manage`. Ma je tylko właściciel systemu.

Zasady:

- Brak prawa daje odmowę także wtedy, gdy ktoś zna identyfikator rekordu.
- Lista (zapytanie) filtruje wyniki tą samą regułą co pojedynczy rekord.
- Cena zakupu, zysk i marża to osobne prawa: `offers.view_cost` w ofercie i `catalog.view_cost` w katalogu. Oba włącza i wyłącza ten sam przełącznik osoby. Serializer bez tego prawa nie zawiera tych pól.

## 3. Zdarzenia (`core/events`)

```
Event
  id, type                "klocek.rzecz.czasownik", np. "offer.version.sent"
  schema_version          wersja formatu treści
  occurred_at
  actor_kind              HUMAN | AUTOMATION | AGENT | CUSTOMER | ANONYMOUS
  actor_id, on_behalf_of  agent działa w imieniu osoby
  automation              kod automatu
  correlation_id          łączy zdarzenia jednej czynności i jednej sprawy
  subject                 ObjectRef (typ, identyfikator)
  customer_id, case_id    do osi czasu (mogą być puste)
  payload                 {"before": …, "after": …} albo dane zdarzenia
  data_class              najwyższa klasa danych w treści (§5)
```

- Zapis tylko przez `ctx.record(...)` wewnątrz czynności, w tej samej transakcji co zmiana.
- Tabela tylko do dopisywania, na dwa sposoby: aplikacja nie ma prawa zmienić ani usunąć wiersza, a wyzwalacz odrzuca `UPDATE`, `DELETE` i `TRUNCATE` każdemu, także właścicielowi tabeli. Właściciel może wyzwalacz wyłączyć, dlatego jego konto służy tylko do migracji.
- Definicja zdarzenia (typ, wersja, pola z klasą danych) jest w `apps/<klocek>/application/events.py`. Nazwa ma dwa albo trzy człony: `case.assigned`, `offer.version.sent`. Zmiana pól to nowa wersja formatu, a odbiorcy obsługują obie. Zasada obowiązuje od pierwszego wdrożenia; wcześniej poprawiamy wersję 1. Pole spoza definicji zatrzymuje zapis, a wartością pola nie może być obiekt, bo ukryłby w sobie inne pola.
- Klasa zdarzenia to najwyższa klasa pól, które niesie, i nigdy niższa niż klasa samego faktu, którą autor podaje jawnie. Historia logowań i dostępu jest cała „nigdy dla AI”. Tę samą klasę dostają zdarzenia zapisane przed kolumną `data_class`.
- Treść ma części `before` i `after` (zmiana) albo `data` (reszta). Zdarzenia nie da się usunąć, więc nie wpisujemy do niego danych osobowych: wystarczy identyfikator osoby i nazwy zmienionych pól.
- Sprawca: człowiek, klient i agent mają identyfikator, agent także osobę, w której imieniu działa (`on_behalf_of`). Automat nie ma konta, tylko kod w kolumnie `automation`, np. `reports.nightly`. `ANONYMOUS` to ktoś, kto nie potwierdził tożsamości, także w otwartej sesji. Pilnują tego także ograniczenia w bazie.
- Doręczanie do odbiorców opisuje `03-architektura.md` §5.
- Oś czasu klienta to zapytanie o zdarzenia z jego `customer_id`, przefiltrowane uprawnieniami i klasą danych.

Dwa konta bazy (`core/database_account.py`):

| Konto | Do czego | Prawa |
|---|---|---|
| właściciel tabel | tylko migracje (`make migrate`, skrypt wdrożenia) | schemat |
| aplikacja (`DATABASE_APP_ROLE`) | API, zadania, polecenia, testy | wiersze: odczyt, dopisanie, zmiana, usunięcie; dziennik zdarzeń: tylko odczyt i dopisanie |

Prawa nadaje każda migracja od nowa, więc nowa tabela działa od razu, a prawo dopisane ręcznie znika. Tabelę tylko do dopisywania oznacza `append_only = True` w modelu; wyzwalacz dodaje jej migracja. `manage.py check_database_account` odmawia, gdy aplikacja łączy się kontem, które mogłoby zmienić albo zasłonić historię: ma tabele, schemat, bazę, prawo do tabel tymczasowych albo choć jedno prawo zmiany w dzienniku.

## 4. Czynności (`core/actions`)

```python
@command(
    name="offers.send",
    description="Wysyła ofertę do klienta",
    permission="offers.send",
    emits="offer.version.sent",
    idempotent=True,
    human_only=True,
)
def send_offer(ctx: Context, *, offer_id: UUID, channel: Channel) -> UUID: ...
```

`Context` niesie: sprawcę, osobę, której prawa decydują, numer łączący, klucz idempotencji i zegar. Agent ma prawa osoby, w której imieniu działa. Automat nie ma osoby, więc kod, który go uruchamia, wymienia jego prawa w `granted`; bez nich dostaje odmowę. Zakresu rekordów automat nie ma: rekord musi istnieć i mieć regułę, a resztę ogranicza lista praw i to, co robi sama czynność.

Harmonogram woła czynności przez `Context.for_schedule(...)`, dozwolone tylko w `tasks.py` klocka. Nie ma klucza, więc nadaje się tylko do czynności, które same sprawdzają, czy jest jeszcze coś do zrobienia (np. `capture.remind`).

`idempotent` i `human_only` nie mają wartości domyślnych: autor czynności decyduje o nich wprost.

Dekorator:

1. odmawia maszynie, gdy czynność jest tylko dla ludzi, i każdemu, kto używa kontekstu zakończonej czynności,
2. otwiera transakcję i dla `idempotent=True` rezerwuje klucz (`IdempotencyRecord`) **przed** wykonaniem; drugie równoczesne wywołanie z tym kluczem czeka na koniec pierwszego,
3. czyta osobę z bazy od nowa i sprawdza prawo do czynności; prawo odebrane w trakcie czekania albo zakończona sesja to odmowa. Jeśli klucz ma już wynik, zwraca go bez ponownego wykonania,
4. wykonuje funkcję; zdarzenie zapisuje ona sama przez `ctx.record(...)`, a prawo do rekordu sprawdza przez `ctx.require_object(...)`,
5. pyta bazę, czy są w niej wszystkie zapisane zdarzenia, przynajmniej jedno; jeśli nie, zgłasza błąd i cofa transakcję. Zdarzenie innego typu niż `emits` też jest błędem,
6. zapisuje wynik pod kluczem.

Klucz idempotencji:

- należy do sprawcy i czynności, więc cudzy klucz nigdy nie oddaje cudzego wyniku,
- ten sam klucz z innymi danymi to odmowa 409; w bazie zostaje tylko skrót danych wejściowych,
- nieudane wywołanie nie zużywa klucza, a utracone prawo zatrzymuje także oddanie starego wyniku,
- czynność wywołana w innej korzysta z ochrony zewnętrznej. Czynności z kluczem nie wolno wywołać z czynności bez klucza,
- chroni tylko zapis w bazie. Mail i plik wysyła reakcja na zdarzenie, po zatwierdzeniu transakcji (`03` §5).

Czynność z kluczem zwraca tylko identyfikator rekordu (`UUID`) albo nic. Ekran czyta resztę zapytaniem, z obecnymi prawami osoby. Gdyby klucz oddawał zapisany obiekt, powtórzenie pokazałoby cenę zakupu komuś, kto stracił do niej prawo.

Reguł pilnują: kontrakt importów `changes-go-through-actions` (klocek nie zapisuje do dziennika sam) i `tests/architecture/action_rules.py` (każda publiczna funkcja w `application/commands.py` jest czynnością, czynności nie ma nigdzie indziej, API nie sięga do modeli, czynność nie buduje sobie kontekstu). Jedyny wyjątek od kontekstu to `apps/today/practice/filling.py`, czyli dane z `make seed`: tylko `for_person`, a pakiet `practice` wolno zaimportować wyłącznie komendzie `seed_day` i testom. Poza lokalną bazą odmawia i komenda, i sama funkcja (`16`, S95).

Rejestr czynności (`core.actions.registry`) zna nazwę, prawo, zdarzenia i opis każdej czynności. Korzystają z niego:

- testy fundamentu (każda czynność odmawia bez prawa, każda zapisuje zdarzenie),
- propozycje (§9): czynność, którą wolno zaproponować, musi być w rejestrze i na osobnej liście `proposables`,
- dokumentacja czynności generowana do `docs/` na żądanie.

Czynność, która wysyła coś do klienta, zmienia cenę, daje rabat albo usuwa dane, ma znacznik `human_only=True`. Sprawca rodzaju `AGENT` albo `AUTOMATION` dostaje odmowę niezależnie od praw.

## 5. Klasy danych (`core/dataclass`)

| Klasa | Przykłady | Strefa i PDF | AI |
|---|---|---|---|
| publiczne | nazwa produktu, parametry, cena sprzedaży w ofercie | tak | tak |
| wewnętrzne | etap sprawy, opiekun, numer oferty | wybrane pola | tak |
| poufne | cena zakupu, zysk, hurtownia, notatka wewnętrzna, „jak z nim rozmawiać” | nigdy | tylko dla osoby z prawem, po decyzji o AI |
| nigdy dla AI | płace, hasła, prywatna poczta, dane logowania do hurtowni | nigdy | nigdy |

- Każde pole modelu ma klasę, także techniczne, bo test nie zgadnie, które pole niesie dane osobowe albo handlowe. Adnotacja otacza pole: `email = confidential(models.EmailField())` (`core/dataclass/fields.py`: `public`, `internal`, `confidential`, `never_for_ai`). Nie zmienia bazy.
- Test przechodzi po wszystkich modelach i nazywa pole bez klasy (`tests/architecture/data_classes.py`). Tabel samego Django nie adnotujemy, więc żadne ich pole nie wyjdzie do AI.
- Rekord zamienia się w dane dla modelu AI tylko przez `fields_for_ai(record, allowed=...)`. Funkcja oddaje pola z dozwolonych klas, pomija pole bez klasy i odmawia, gdy ktoś dopuści „nigdy dla AI”. Rekord z własną klasą (`data_class` w zdarzeniu) wychodzi tylko wtedy, gdy ta klasa jest dozwolona; pusta klasa to odmowa. Treść zdarzenia (`payload`) nie wychodzi tą drogą wcale: reakcja dostaje ją razem z klasą (`RecordedEvent.data_class`), a o podaniu jej agentowi zdecydujemy, gdy pierwszy agent będzie jej potrzebował. Woła ją tylko bramka AI, a ta dopuszcza dziś klasy publiczne i wewnętrzne (`10` §3).
- Logi maskują telefon i e-mail niezależnie od klasy. Z błędów bazy wycinają wartości (`DETAIL`, `CONTEXT`, `LINE`, „invalid input”), bo Postgres dopisuje do nich cały odrzucony wiersz, np. cenę zakupu. Nie obejmuje to logów samego Postgresa: na serwerze ustawiamy `log_error_verbosity=terse`, `log_min_error_statement=panic` i angielskie komunikaty (krok 0.15).

## 6. Moduły (`core/modules`)

- Każdy klocek rejestruje moduł w `apps.py`: `modules.register(Module("offers", "Oferty", on_from_start=True, menu=(MenuItem("Oferty", "/oferty", Area.SALES, "offers.view"),)))`. Kod modułu to nazwa pakietu. Klocek bez modułu i pozycja menu z nieznanym prawem zatrzymują testy (`tests/fundamentals/test_every_module.py`).
- Wyłączony moduł znika z menu, pulpitu i powiadomień, a jego API odpowiada 404, także właścicielowi. Dane zostają. Widok niczego nie sprawdza sam: robi to każde uprawnienie API na podstawie pakietu widoku. Kontrola startowa odrzuca widok, który by to ominął: z własnym uprawnieniem (także pod adresem publicznym) albo trzymany w rdzeniu, a korzystający z prawa klocka. Pod adresem niepublicznym niezalogowana osoba dostaje 401 jak zawsze.
- Wyłączenie działa na menu i API. Reakcje na zdarzenia i zadania w tle klocka biegną dalej, żeby dane były kompletne (S35).
- Przełącznik można ustawić dla firmy albo dla jednej osoby (próba nowego modułu). Przełącznik osoby wygrywa z firmowym, a bez żadnego obowiązuje `on_from_start`. Wyłączenie dla firmy zdejmuje osobom ich własne włączenia, więc po nim nikt modułu nie ma; potem można go znowu dać wybranej osobie. Punkt publiczny pyta tylko o przełącznik firmy.
- Zmienia go czynność `modules.switch` (prawo `modules.manage`, tylko właściciel i tylko człowiek), ze zdarzeniem `module.switched`. Jest to decyzja o dostępie, więc tabela i zdarzenie są „nigdy dla AI”. Moduł z `can_be_off=False` odmawia wyłączenia. Ekranu i punktu API do zmiany jeszcze nie ma.
- `GET /api/v1/menu` oddaje obszary i pozycje, które osoba może otworzyć: moduł włączony i prawo z pozycji.
- Nie da się wyłączyć: uprawnień, dziennika zdarzeń, numeracji ofert, zasad liczenia pieniędzy, ochrony danych i paska „Wymaga reakcji”.
- Przełączniki są przy modułach, a nie przy drobiazgach: każdy przełącznik podwaja liczbę wariantów do sprawdzenia.

## 7. Czas i dni robocze (`core/calendar`)

- `Clock` to port (`core/domain/clock.py`, żeby mogła go przyjąć każda domena). `SystemClock` jest jedynym miejscem z `timezone.now()`; pilnuje tego ruff (`TID251`), poza `auto_now` i `timezone.localtime()` bez argumentu, których nie rozpoznaje. Testy używają `FixedClock`.
- `BusinessCalendar`: dni robocze bez sobót, niedziel i świąt ustawowych w Polsce (także 24 grudnia) oraz godziny pracy firmy z `Setting`. Święta zna biblioteka `holidays`, porównywana z `shared/test-vectors/holidays-2027.json`.
- Godziny pracy (`WorkingHours`) to jedna para otwarcie–zamknięcie i lista dni tygodnia. Kalendarz dostaje je z zewnątrz i nie ma wartości domyślnej. Dzień roboczy to zawsze poniedziałek–piątek bez świąt, także gdy firma pracuje w sobotę: sobota liczy się wtedy tylko do minut pracy.
- Dwie operacje: `add_business_days(date, n)` i `add_working_minutes(datetime, n)`. Przypadki w `shared/test-vectors/workdays-*.jsonl`.
- „Dzisiaj” to `company_day(clock.now())`: data na zegarze firmy, nie w UTC. Funkcje dni nie przyjmują `datetime`, bo gubiłyby święta.
- Biblioteka zna lata 1925–2100. Rok spoza zakresu to błąd, nie rok bez świąt.
- Minuty liczymy na zegarze firmy (Europe/Warsaw), także w noc zmiany czasu. Moment bez strefy i liczba ujemna to błąd. Zero dni albo minut zwraca ten sam moment.
- Terminy reguł („zadzwoń po 2 dniach roboczych”, „odpowiedz w 60 minut pracy”) liczymy tylko tymi funkcjami.

## 8. Pieniądze (`core/domain/money.py`)

- `Money(amount: Decimal, currency: str = "PLN")`, zawsze dwa miejsca, `ROUND_HALF_UP`. Tworzenie z czegokolwiek poza `Decimal` (także `float` i `int`) zgłasza błąd. Kwota mieści się w `NUMERIC(12,2)`, waluta to trzy wielkie litery.
- `VatRate`: kod i stawka (`23`, `8`, `5`, `0`, `zw`, `np`). Stawki są danymi z datą obowiązywania; `vat_rate_on(kod, dzień)` zwraca obowiązującą. Zmiana stawki to nowy wpis, a stary dostaje `valid_to`. `zw` i `np` liczą się jak 0%, ale nie są stawką `0`.
- Dodawanie i odejmowanie tylko w tej samej walucie. Mnożenie przez ilość i dzielenie przez liczbę zwracają `Money` po jednym zaokrągleniu. Cenę z marży i netto z brutto liczymy dzieleniem, nie mnożeniem przez odwrotność: 1100,11 zł z marżą 12% to 1250,13 zł, a odwrotność daje 1250,12 zł.
- Błędy reguł dziedziczą po `DomainError` (`core/domain/errors.py`): mają stały kod dla API i dane, a nie tekst dla użytkownika. Tekst wyjątku trafia do logów, więc wymienia tylko nazwy danych. Handler API wypuszcza jawnie wybrane pola, nigdy całe `details`. Pomyłka programisty, na przykład `float`, to `TypeError`.
- Reguły ofert (sumy, zysk, marża, narzut) są w `apps/offers/domain/pricing.py` i korzystają z tych typów.
- Oba pliki są na liście „stop”: zmiana istniejącego zachowania wymaga decyzji Krystiana.

## 9. Powiadomienia, pliki, wyszukiwanie, uwagi

| Mechanizm | W fali 0 i 1A | Później |
|---|---|---|
| Powiadomienia | w aplikacji: lista i licznik | telefon i poranny skrót w fali 2 |
| Pliki | port `FileStorage`, katalog lokalny, sprawdzanie uprawnień, limit rozmiaru i typu | magazyn w UE przed prawdziwymi danymi |
| Wyszukiwanie | rejestr funkcji klocków, jedno pole szukania w panelu | szukanie po znaczeniu po fali 2 |
| Uwagi | przycisk „Uwaga” na każdym ekranie zapisuje `Feedback` z adresem ekranu | przegląd uwag przy odbiorze fali |
| Ustawienia | `Setting` z historią: godziny pracy, czas bezczynności sesji; klocki dopisują swoje (czasy odpowiedzi, ważność ofert) | ekran Ustawień w 1B |

### Powiadomienia (`core/notifications`)

- Powiadomienie tworzy reakcja na zdarzenie: `notify(event, recipients=..., text=..., module="cases", clock=clock)`. To samo zdarzenie doręczone dwa razy mówi raz (`notification_tells_once`). Wyłączone konto nic nie dostaje, poza ostrzeżeniami o dostępie (`even_disabled=True`): czekają na powrót osoby. Nieznany kod modułu to błąd.
- Reakcja wybiera osoby, które mogą zobaczyć to, o czym mówi tekst. Tekst zostaje czytelny także po odebraniu prawa, więc nie ma w nim cen, tajemnic ani danych klienta: ekran bierze je z rekordu, na który wskazuje `subject`. Cała tabela jest „nigdy dla AI”.
- `GET /api/v1/notifications` oddaje licznik nieprzeczytanych i 50 wiadomości: najpierw nieprzeczytane, potem przeczytane, w obu grupach od najnowszych. Po oznaczeniu widocznych przychodzą następne, więc zalew drobnych wiadomości nie ukryje ostrzeżenia. Wiadomość podaje, kiedy coś się stało (`occurred_at`) i kiedy ją przeczytano (`read_at`). `POST /api/v1/notifications/read` oznacza wskazane jako przeczytane. Oba dotyczą tylko zalogowanej osoby. Cudzy i nieistniejący identyfikator dają tę samą odpowiedź.
- Powiadomienia wyłączonego modułu znikają z listy i licznika, a po włączeniu wracają.
- W panelu jest dzwonek z licznikiem u góry każdego ekranu i okno z listą (`frontend/src/features/notifications/`). Samo otwarcie okna niczego nie oznacza: robi to przycisk „Oznacz jako przeczytane” dla widocznych albo wejście w wiadomość. Licznik odświeża zmiana ekranu, powrót do karty przeglądarki i otwarcie listy, bez pytania w tle, bo każde żądanie przedłuża sesję. Wiadomość o sprawie i o kliencie prowadzi do karty, pozostałe są samym tekstem. Zdarzenie o czymś bez własnego ekranu (komentarz) podaje w `notify(about=...)`, dokąd prowadzi. Przeczytane pokazują godzinę przeczytania. Przycisk czeka, aż lista się odświeży i chwilę postoi, żeby nie oznaczyć tego, czego nikt nie widział. Awaria zmienia dzwonek, więc nie wygląda jak brak nowych.
- Oznaczenie przeczytanego nie jest czynnością i nie zostawia zdarzenia: dotyczy tylko własnej skrzynki.
- Każdy właściciel, także sprawca i właściciel wyłączony, dostaje powiadomienie o zmianie dostępu, wyłączeniu konta, wyzerowaniu drugiego składnika i przełączeniu modułu (`core/auth/application/reactions.py`). Tekst mówi, co się zmieniło, w którą stronę, komu i kto to zrobił.
- O nowym haśle, kluczu dostępu, kodzie z aplikacji i kodach zapasowych dowiaduje się osoba, której konta to dotyczy, a przy koncie właściciela wszyscy właściciele. Nowy rodzaj zdarzenia bezpieczeństwa musi trafić na listę ostrzeżeń albo na listę cichych (test).

### Pliki (`core/files`)

- Plik należy do rekordu (`owner_kind`, `owner_id`) i jest tak samo zamknięty jak on. Klocek rejestruje swoje rekordy przez `file_owners.register(FileOwner(...))`: model, moduł, prawo do oglądania, prawo do dodawania i klasa danych. Plik rekordu spoza rejestru jest zamknięty także dla właściciela firmy.
- Prawa sprawdzamy przy każdym pobraniu, według stanu na teraz. Cudzy plik, nieistniejący i plik wyłączonego modułu dają tę samą odmowę (403 `record_denied`).
- Typ rozpoznajemy po pierwszych bajtach: JPG, PNG, WebP, HEIC i PDF. Rozszerzenie musi pasować. Typ podany przez przeglądarkę nic nie znaczy.
- Limity: 20 MB na plik oraz 300 plików i 2 GB na osobę w godzinie, liczone pod blokadą osoby. Żądanie bez sesji i za duże żądanie odpadają po nagłówkach, zanim ktokolwiek przeczyta treść, bo sprawdzenie CSRF czyta formularz przed logowaniem. Działa to tylko pod WSGI, dlatego projekt nie ma wejścia ASGI.
- Najpierw powstaje rekord (klucz powtórzenia, prawa, limity), potem treść, w jednej transakcji. Odrzucona wysyłka nie zostawia niczego na dysku, a pełny dysk nie zostawia rekordu.
- Pobranie to zawsze załącznik z `nosniff` i CSP z `sandbox`, więc plik nie uruchomi się jako nasza strona.
- Treść leży w magazynie pod skrótem SHA-256, a nazwa i prawa w `StoredFile`. Dwa pliki z tą samą treścią dzielą jeden zapis, więc usunięcie jednego nie może skasować treści.
- Klocek dodaje plik przez `add_file`. Czynność `files.add` tylko zapisuje rekord i jest dla ludzi: kto podałby cudzy skrót, dostałby cudzą treść.
- Katalog wskazuje zmienna `FILES_ROOT`, domyślnie `~/.prokom-crm/files`; produkcja bez tej zmiennej nie wstaje. `check --deploy` odmawia katalogu wewnątrz kodu, a każde polecenie `manage.py` odmawia rejestracji z nieznanym modułem, prawem albo bez reguły rekordu.

### Wyszukiwanie (`core/search`)

- Klocek rejestruje `SearchSource`: rodzaj rekordu, model, moduł, prawo do oglądania, funkcję `find` i nazwę i dopowiedzenie do pokazania. `find` oddaje zapytanie od najlepszego trafienia, bez limitu.
- O prawa dba rdzeń, nie klocek: `search(user, text)` pomija wyłączone moduły i źródła bez prawa, a wynik zawęża regułą rekordu (`record_rules`). Źródło, które samo obcina wynik przed sprawdzeniem praw, kończy się błędem, a źródło z nieznanym modułem, prawem albo bez reguły rekordu zatrzymuje polecenia `manage.py` (także `migrate` i CI).
- Najkrótszy tekst to 2 znaki, najdłuższy 200, a z jednego źródła bierzemy 5 trafień. `POST /api/v1/search` oddaje rodzaj, identyfikator, nazwę i jedno słowo dopowiedzenia; prawo `search.use` mają wszyscy poza rolą „tylko czas pracy”.
- Źródła: klient (nazwa, skrót, osoba, NIP, telefon, e-mail), sprawa (tytuł, numer; przy równym trafieniu najpierw otwarte) i czekający szkic (pierwsze 500 znaków tekstu i telefon, jakkolwiek wpisany). Właściciel systemu znajduje też cudze szkice. Zarchiwizowanych i scalonych kart pasek nie pokazuje.
- `fitting` znajduje nazwę mimo braku polskich liter i literówki (`unaccent`, `pg_trgm`). Każde słowo musi pasować: jako kawałek albo, od 4 liter, podobieństwem co najmniej 0,5. Liczba musi się zgadzać co do cyfry. Oba rozszerzenia dodaje migracja `core/search`; na PostgreSQL może to zrobić właściciel bazy, bez konta administratora.
- `find` i nazwa trafienia korzystają tylko z pól, które widzi każdy z prawem do oglądania. Szukanie po nazwie hurtowni albo notatce zdradziłoby ukrytą treść samym trafieniem.

### Uwagi (`core/feedback`)

- Przycisk „Uwaga” jest na każdym ekranie, także w pasku jako akcja „Wyślij uwagę”. Ponowienie tej samej treści ma ten sam klucz, więc zapisze się raz.
- Przycisk „Uwaga” wysyła `POST /api/v1/feedback`: ekran i tekst do 2000 znaków. Może to zrobić każdy zalogowany pracownik (`feedback.send`), do 60 razy w godzinie.
- Ekran to sama ścieżka. Adres z parametrami jest odrzucany, bo w parametrach bywa to, czego ktoś szukał.
- Treść jest poufna, a zdarzenie `feedback.sent` jej nie zawiera. Uwagi czyta się przy odbiorze fali; ekranu do nich nie ma.

### Propozycje (`core/proposals`)

`Proposal` to czynność, którą wymyślił automat albo agent, a o której decyduje człowiek. Do decyzji nic się nie zmienia.

- Klocek mówi, że czynność wolno proponować, przez `proposables.register(Proposable(action="cases.create", module="cases", read=..., preview=...))`. Czynności spoza tej listy zaproponować się nie da, choćby były w rejestrze czynności. `read` zamienia teksty na dane wejściowe czynności i odmawia nieznanego pola, a `preview` mówi słowami, co się stanie.
- `proposals.make` zapisuje treść, podgląd, autora (kod automatu albo agenta), osobę, dla której powstała, i to, na czym się opiera (`basis`). Osoba musi mieć prawo do samej czynności; bez niego propozycja nie powstaje. Kto przygotowuje propozycję kosztem (np. pytaniem do modelu), pyta najpierw `require_may_propose`.
- `proposals.accept` woła czynność z rejestru, tę samą co ekran, w tej samej transakcji i z prawami osoby, która przyjmuje. Poprawki idą osobno: `content` zostaje taki, jaki był, a `corrections` trzyma tylko zmienione pola. Zwraca identyfikator rekordu, który powstał.
- `proposals.reject` niczego nie wykonuje. O propozycji decyduje się raz.
- Treść może nazywać klienta, więc wiersz ma pole terminu (`keep_until`), na razie puste (S118).
- Przyjąć i odrzucić może tylko człowiek (`human_only`). Propozycję widzi osoba, dla której powstała, i właściciel.
- Zdarzenia: `case.created` ma sprawcę „człowiek”, a `proposal.accepted` z tym samym numerem łączącym (`correlation_id`) wskazuje propozycję, wymienia nazwy poprawionych pól i utworzony rekord. Treści w dzienniku nie ma.
- Wyłączony moduł czynności zatrzymuje nowe propozycje i przyjęcie czekających (S35). Odrzucić można zawsze.

### Osobiste ustawienia (`core/preferences`)

- `GET` i `PUT /api/v1/me/preferences`: wygląd panelu jednej osoby. Adres nie przyjmuje niczyjego identyfikatora, więc cudzych ustawień nie da się podać. Zasady: `17-wyglad.md` §3.

### Ustawienia (`core/settings`)

- Kod deklaruje ustawienie jako `SettingKey`: klucz, opis, wartość startowa i funkcja `read`, która zamienia zapisany JSON na wartość albo odmawia. Klucz spoza rejestru to błąd.
- Zmiana to nowy wpis od tej chwili, a poprzedni dostaje `valid_to`. Przedział obejmuje początek i nie obejmuje końca. Baza pilnuje, że obowiązuje jedna wartość.
- Czytamy przez `current(ustawienie)` albo `value_at(ustawienie, moment)`. Przed pierwszą zmianą obowiązuje wartość startowa z kodu, więc po wdrożeniu nie zmieniamy jej w kodzie, tylko czynnością: inaczej zmieniłaby się przeszłość.
- Zapisana wartość, która nie pasuje już do kodu, to błąd serwera (`StoredSettingError`), a nie ciche użycie wartości startowej. Jedyny wyjątek to czas bezczynności: tam obowiązuje najkrótszy dozwolony, z wpisem w logu, bo błąd zamknąłby drogę także właścicielowi.
- Ułamki zapisujemy jako tekst, nie `float`. Konto aplikacji może wpis dodać i zamknąć (`valid_to`), ale nie zmienić ani usunąć.
- Zmienia czynność `settings.change` (prawo `settings.manage`, tylko właściciel i tylko człowiek). Zdarzenie `setting.changed` wymienia klucz, bez wartości.
- `company_calendar()` daje kalendarz z godzinami pracy z ustawienia `company.working_hours` (start: 9:00–17:00, poniedziałek–piątek).

## 10. Dziesięć testów fundamentu

Są w `backend/tests/fundamentals/` i biegną w każdym PR. Źródło: `10-ai-fundament.md`.

| Nr | Test | Od kroku |
|---|---|---|
| 1 | każda zarejestrowana czynność zapisuje zdarzenie | 0.4 |
| 2 | ekran i agent wywołują tę samą czynność (API woła funkcję z rejestru) | 0.4, pełny od 1.11 |
| 3 | sprawca bez prawa dostaje odmowę, także gdy zna identyfikator | 0.3 |
| 4 | pole bez klasy danych nie trafia do modelu AI | 0.5 |
| 5 | dane klasy „nigdy dla AI” nie przechodzą przez bramkę | 1.11 |
| 6 | polecenie ukryte w treści testowego maila nie wywołuje czynności | 1.11 |
| 7 | podwójne wysłanie z tym samym kluczem nie tworzy dwóch rekordów | 0.4 |
| 8 | zamiana dostawcy AI na atrapę nie wymaga zmian poza bramką | 1.11 |
| 9 | indeks wyszukiwania da się skasować i odbudować | gdy powstanie indeks |
| 10 | po wyłączeniu AI wszystkie testy CRM przechodzą | 1.11 |
