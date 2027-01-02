# 14. Plan realizacji

Kroki fal 0 i 1A oraz fal 1E (E-sklep) i 5S (Sklep stacjonarny) z kryteriami akceptacji (KA). Dalsze fale są opisane jako epiki: ich kroki rozpisujemy po odbiorze poprzedniej fali, bo uwagi z używania zmienią zakres (`prompty/06-rozpisanie-fali.md`).

## Jak czytać krok

| Pole | Znaczenie |
|---|---|
| Cel | po co krok istnieje, jednym zdaniem |
| Zakres / Poza zakresem | co powstaje i czego w tym kroku nie ruszamy |
| Obszar | katalogi, które krok może zmieniać; rozłączne obszary mogą iść równolegle |
| Zależy od | kroki, które muszą być zakończone |
| Człowiek | czy krok czeka na coś od Krystiana |
| Dokument | co przeczytać przed pracą |
| KA | kryteria akceptacji; każde ma test |

Status kroku: `do zrobienia`, `w toku`, `czeka na Krystiana`, `zakończony (PR #…)`. Status zmienia ostatni PR kroku. Zmiana zakresu, kolejności albo KA kroku jest na liście „stop”.

Kroki rdzenia (0.2–0.5) i 0.1 wykonuje sesja prowadząca, po kolei. Pozostałe mogą iść równolegle według pola „Obszar”.

## Etapy

Etap to część fali, którą Krystian uruchamia jednym poleceniem `/fala`. Po ostatnim kroku etapu powstaje opracowanie etapu.

| Etap | Kroki |
|---|---|
| 0-A | 0.1 |
| 0-B | 0.2–0.7 |
| 0-C | 0.14 |
| 0-D | 0.15 |
| 0-F | 0.8–0.13 |
| 1A-1 | 1.1–1.10 |
| 1A-2 | 1.11–1.16 |
| 1A-3 | 1.17–1.19 |
| 1A-4 | 1.20 |
| 1E-1 | 1E.1–1E.3 |
| 1E-2 | 1E.4–1E.7 |
| 1E-3 | 1E.8–1E.11 |
| 1E-4 | 1E.12–1E.16 |
| 5S-1 | 5S.1–5S.2 |
| 5S-2 | 5S.3–5S.6 |
| 5S-3 | 5S.7–5S.10 |
| 5S-4 | 5S.11 |

Etapy 0-E (przejście na prywatne repozytorium) i 1A-5 (uruchomienie z prawdziwymi danymi) nie mają własnych kroków.

---

## Fala 0. Fundament i próby

### 0.1 Szkielet repozytorium i zielone CI
- **Status:** zakończony (PR #5)
- **Cel:** repozytorium, w którym `make check` i CI działają od pierwszego dnia i trwają minuty.
- **Zakres:** backend (Django 5.2 LTS, DRF, drf-spectacular, Celery, structlog), frontend (Next.js w wersji z grudniowymi poprawkami bezpieczeństwa lub nowszej, TypeScript strict, Tailwind, Vitest, Playwright), `infra/compose.dev.yml` (PostgreSQL, Redis), ustawienia `base/dev/test/prod`, import-linter, liniowe migracje, `shared/openapi.yaml`, punkt `GET /api/v1/health`, strona startowa panelu wołająca ten punkt przez wygenerowanego klienta.
- **Źródło:** sprawdzone elementy z aplikacji ofert (`prokom-oferty`): układ ustawień, konfiguracja ruff, mypy i import-linter. Nie kopiuj jej klocków domenowych.
- **Poza zakresem:** logowanie, modele biznesowe, wygląd.
- **Obszar:** całe repozytorium (sesja prowadząca, bez równoległych budowniczych).
- **Zależy od:** nic.
- **Człowiek:** tak, przed startem: repozytorium istnieje, zestaw jest wypchnięty, wykonane kroki z `START-TUTAJ.md`.
- **Dokument:** `03-architektura.md`, `11-strategia-testow.md`, `13-ci-cd-i-pr.md`, ADR 0001–0012.
- **KA:**
  1. `make setup && make check` przechodzi na czystym klonie bez żadnego pliku `.env`.
  2. PR przechodzi cztery sprawdzenia w CI; czas biegu poniżej 5 minut (`make ci-czasy`).
  3. `make services` w CI uruchamia tylko bazę i Redis w mniej niż 20 sekund.
  4. Baza testowa ma nazwę wyliczoną z katalogu worktree; dwa worktree uruchamiają `make check` jednocześnie bez błędu.
  5. Kontrakty import-linter: `domain-is-pure`, `layers`, `core-knows-no-app`, `infrastructure-via-container`. Test architektury pilnuje granicy między klockami. Osobny test dowodzi, że każdy kontrakt łapie podłożone naruszenie.
  6. Dwie migracje tego samego klocka z dwóch gałęzi dają konflikt w Git (`max_migration.txt`).
  7. Test bez znacznika `slow` trwający ponad 5 sekund kończy się błędem. `pytest -n auto` działa.
  8. `shared/openapi.yaml` jest w repozytorium i `make check-api-contract` wykrywa rozjazd.
  9. Zmiana tylko w `docs/` daje bieg CI krótszy niż minuta.
  10. Wersje języków i głównych bibliotek są zapisane w ADR 0001; odstępstwa od ADR 0001–0012 są opisane w PR.
  11. Bezpieczeństwo od startu (`21-bezpieczenstwo-od-startu.md`): API domyślnie odmawia, a publiczne punkty są na jawnej liście; `health` nie zdradza wersji ani konfiguracji.
  12. Zestaw `backend/tests/security/` istnieje i sprawdza nagłówki (HSTS, CSP, `nosniff`, `frame-ancestors`), ciasteczka i brak trybu debug w ustawieniach `prod`.
  13. Reguły `S` w ruff są włączone; menedżery pakietów pomijają wersje młodsze niż 7 dni; `make check-deps` i `make check-workflows` przechodzą.

### 0.2 Rdzeń: typy domeny, czas i dni robocze
- **Status:** zakończony (PR #7, #8, #9)
- **Cel:** jedno miejsce dla pieniędzy, identyfikatorów, błędów i kalendarza.
- **Zakres:** `Money`, `VatRate`, `DomainError`, identyfikatory (ADR 0009), `ObjectRef`, port `Clock` z `SystemClock` i `FixedClock`, `BusinessCalendar` (święta PL, godziny pracy z ustawień).
- **Poza zakresem:** reguły ofert, ekran ustawień.
- **Obszar:** `backend/core/domain/`, `backend/core/calendar/`, `shared/test-vectors/` (tylko dopisywanie).
- **Zależy od:** 0.1.
- **Człowiek:** nie.
- **Dokument:** `05-rdzen.md` §7–8.
- **KA:**
  1. Wszystkie przypadki z `workdays-business-days.jsonl` i `workdays-working-minutes.jsonl` przechodzą.
  2. Święta 2027 z biblioteki zgadzają się z `holidays-2027.json`.
  3. `Money` odrzuca `float`, zaokrągla `ROUND_HALF_UP`, nie pozwala dodać dwóch walut.
  4. `core/domain` nie importuje Django (kontrakt przechodzi), pokrycie `money.py` to 100% gałęzi.
  5. Identyfikator jest stały, sortowalny po czasie utworzenia i serializuje się do napisu.

### 0.3 Rdzeń: konta pracowników, drugi składnik, uprawnienia
- **Status:** zakończony (PR #10, #11, #12)
- **Cel:** nikt nie zobaczy danych bez konta, drugiego składnika i prawa.
- **Zakres:** `StaffUser`, logowanie, TOTP z kodami zapasowymi, ograniczenie prób, sesje, role startowe, rejestr praw, `AccessSwitch`, reguły prawa do rekordu, API logowania i „kim jestem”, komenda `seed_demo` z kontami ćwiczebnymi.
- **Poza zakresem:** konta klientów, ekran zarządzania osobami (1B).
- **Obszar:** `backend/core/auth/`, `backend/core/permissions/`.
- **Zależy od:** 0.2.
- **Człowiek:** nie.
- **Dokument:** `05-rdzen.md` §1–2, `09-bezpieczenstwo-rodo.md` §2.
- **KA:**
  1. Bez drugiego składnika każde API poza logowaniem odpowiada 401.
  2. Sześć błędnych prób blokuje logowanie na ustawiony czas; zdarzenie zostaje zapisane.
  3. Zmiana hasła i wyłączenie konta kończą wszystkie sesje tej osoby.
  4. Osoba bez prawa dostaje 403, także gdy zna identyfikator; lista nie zwraca cudzych rekordów.
  5. Każda zmiana `AccessSwitch` zostawia ślad: kto, komu, co, kiedy.
  6. Test architektury: każdy widok API deklaruje prawo; widok bez deklaracji zatrzymuje testy.
  7. Subagent `security-reviewer` nie zgłasza uwag blokujących.
  8. Hasła: Argon2id i odmowa dla haseł ze znanych wycieków. Odpowiedź i czas logowania nie zdradzają, czy konto istnieje.
  9. Właściciel systemu loguje się kluczem dostępu (WebAuthn) albo TOTP; pozostali co najmniej TOTP. Kod TOTP działa raz.
  10. Identyfikator sesji zmienia się po zalogowaniu. Czynności wrażliwe wymagają ponownego potwierdzenia tożsamości.
  11. Test przechodzi przez całą tabelę rola × punkt API; nowy punkt bez wpisu w tabeli zatrzymuje CI.

### 0.4 Rdzeń: zdarzenia i czynności
- **Status:** zakończony (PR #15, #16, #17, #18, #19, #20, #21)
- **Cel:** każda zmiana ma sprawcę, ślad i ochronę przed powtórzeniem.
- **Zakres:** `Event` (tylko dopisywanie), `ctx.record`, doręczanie do odbiorców przez zadanie (co najmniej raz), dekorator `@command`, `Context`, rejestr czynności, `IdempotencyRecord`, znacznik `human_only`.
- **Poza zakresem:** silnik reguł, powiadomienia na telefon.
- **Obszar:** `backend/core/events/`, `backend/core/actions/`, `backend/tests/fundamentals/`, konto bazy (`backend/core/database_account.py`, `backend/core/management/`, `backend/config/settings/`, `Makefile`, `infra/`), historia logowań w `backend/core/auth/`.
- **Zależy od:** 0.3.
- **Człowiek:** nie.
- **Dokument:** `05-rdzen.md` §3–4, ADR 0002, `10-ai-fundament.md`.
- **KA:**
  1. `UPDATE` i `DELETE` na tabeli zdarzeń kończą się błędem bazy.
  2. Czynność, która nie zapisała zadeklarowanego zdarzenia, cofa transakcję i zgłasza błąd.
  3. Drugie wywołanie z tym samym kluczem idempotencji zwraca pierwszy wynik i nie tworzy rekordu ani zdarzenia.
  4. Błąd w odbiorcy nie cofa zapisanej zmiany; zdarzenie jest doręczane ponownie; odbiorca widzi je co najmniej raz.
  5. Sprawca `AGENT` i `AUTOMATION` dostaje odmowę przy czynności `human_only`.
  6. Testy fundamentu 1, 3 i 7 przechodzą po całym rejestrze czynności (na czynności wzorcowej).
  7. Zdarzenie ma numer łączący; wszystkie zdarzenia jednej czynności mają ten sam.
  8. Aplikacja łączy się z bazą kontem, które nie może zmienić ani usunąć zdarzenia i nie jest właścicielem tabel; migracje mają osobne konto.

### 0.5 Rdzeń: klasy danych, moduły, ustawienia, powiadomienia, pliki
- **Status:** zakończony (PR #27–#32)
- **Cel:** reszta wspólnych mechanizmów, zanim powstanie pierwszy klocek.
- **Zakres:** adnotacja klasy danych i test „pole bez klasy”, `ModuleSwitch` z rejestrem modułów i menu, `Setting` z historią, `Notification` w aplikacji, port `FileStorage` z adapterem lokalnym, rejestr wyszukiwania, `Feedback`.
- **Poza zakresem:** ekran Ustawień, powiadomienia na telefon, magazyn plików w chmurze.
- **Obszar:** `backend/core/dataclass/`, `modules/`, `settings/`, `notifications/`, `files/`, `search/`, `feedback/`.
- **Zależy od:** 0.4.
- **Człowiek:** nie.
- **Dokument:** `05-rdzen.md` §5–6 i §9.
- **KA:**
  1. Model z polem bez klasy danych zatrzymuje testy z komunikatem, które pole poprawić.
  2. Wyłączony moduł znika z menu z API, jego punkty odpowiadają 404, a dane zostają.
  3. Zmiana ustawienia tworzy nowy wpis z datą; odczyt „na dzień” zwraca wartość obowiązującą wtedy.
  4. Plik da się pobrać tylko z prawem do obiektu, do którego należy; zły typ albo rozmiar jest odrzucany.
  5. Test fundamentu 4 przechodzi: pole bez klasy nie trafia na wyjście „dla AI”.
  6. Typ pliku jest rozpoznawany po treści; HTML i SVG udające zdjęcie są odrzucane; pobranie ma `Content-Disposition` i `nosniff`.

### 0.6 Panel: system wyglądu, logowanie, menu i pasek
- **Status:** zakończony (PR #35, #36, #37, #38)
- **Cel:** jedna rama ekranów w nowym wyglądzie, w której powstaną wszystkie funkcje.
- **Zakres:** cztery części, każda jako osobne PR:
  - **A. Tokeny i komponenty.** `tokens.css` dla trzech marek w dwóch trybach, krój Geist z repozytorium, komponenty z listy w `17-wyglad.md` §5, `format.ts`, strona podglądu komponentów dostępna tylko w trybie deweloperskim i w testach, `make shots`.
  - **B. Osobiste ustawienia.** Mały backend `core/preferences/`: `GET` i `PUT /api/v1/me/preferences`, tylko własne konto, lista dozwolonych pól i wartości. Atrybuty na `<html>` wpisuje serwer. Zakres 0.6: tryb, gotowy zestaw, wielkość tekstu, szerokość menu.
  - **C. Logowanie.** Ekran `L-Zespol`: hasło, potem kod albo klucz dostępu, kody zapasowe, ponowne potwierdzenie przy czynności wrażliwej, blokada po zbyt wielu próbach. Po zalogowaniu, wylogowaniu i wygaśnięciu sesji pełne wczytanie strony, żeby następna osoba przy tym komputerze nie zobaczyła cudzych danych.
  - **D. Powłoka.** Menu z rejestru modułów, układ telefonu, pasek u góry w zakresie „przejdź do ekranu”, stany z planszy `Stany`, przycisk „Uwaga”, wejście `(strefa)` z pustą stroną startową.
- **Poza zakresem:** ekrany klocków, dowolne kolory i tła, przestawianie menu, kafle, polecenia w pasku, logowanie klientów.
- **Obszar:** `frontend/`, `backend/core/preferences/`.
- **Zależy od:** 0.1 (część A), 0.3 i 0.5 (pozostałe).
- **Człowiek:** nie.
- **Dokument:** `17-wyglad.md`, `22-pasek.md` §1–3, `05-rdzen.md` §1 i §6, `.claude/rules/frontend.md`, ADR 0013 i 0015.
- **KA:**
  1. Żaden komponent nie ma koloru, promienia ani kroju wpisanego ręcznie (reguła lint z testem na złym przykładzie).
  2. Test kontrastu czyta `tokens.css` i sprawdza pary z `17-wyglad.md` §2 dla sześciu zestawów i sześciu gotowych motywów: co najmniej 4,5:1.
  3. Zmiana trybu, zestawu, wielkości tekstu i szerokości menu działa od razu, zostaje po odświeżeniu i na drugim urządzeniu, a strona nie mruga przy wejściu (test e2e: pierwszy odmalowany kadr ma właściwy tryb).
  4. `PUT` z nieznanym polem albo wartością jest odrzucany; nie da się odczytać ani zmienić cudzych ustawień.
  5. Ścieżka e2e 1: logowanie z drugim składnikiem, ekran startowy, wylogowanie. Klucz dostępu działa zamiast kodu.
  6. Menu pokazuje tylko pozycje z API: wyłączony moduł i brak prawa dają ten sam wynik, brak pozycji.
  7. Menu ma pełną wysokość okna przy 700, 900 i 1400 px, a nic w nim nie jest ucięte. Szerokość zmienia mysz i klawiatura.
  8. Ctrl K otwiera pasek, strzałki i Enter przechodzą do ekranu, Escape oddaje fokus.
  9. Cel dotyku co najmniej 44 px, widoczny fokus, zero błędów testu dostępności na logowaniu i powłoce w obu trybach.
  10. Długie nazwy i kwoty z `17-wyglad.md` §5 nie wychodzą poza kartę przy 390, 1024 i 1600 px.
  11. Przy `prefers-reduced-motion` nic się nie przesuwa; przy `prefers-reduced-transparency` szkło jest pełnym tłem.
  12. Kod `(strefa)` nie może importować funkcji panelu (reguła lint z testem).
  13. CSP bez `unsafe-inline` dla skryptów; żaden token sesji nie leży w `localStorage`; skrypt wpisany w nazwę nie wykonuje się (test e2e).
  14. `make shots` działa w dwóch worktree jednocześnie (porty wyliczane).
  15. Zrzuty 1440 i 390 px porównane z `L-Zespol`, `Pasek-Szukaj`, `Stany`, `T-Wiecej`; różnice opisane w PR.

### 0.7 Program w firmie: szkielet i kanał do CRM
- **Status:** zakończony (PR #39, #41, #43)
- **Cel:** sprawdzony kanał, którym dane z firmy dotrą do CRM, zanim poznamy bazę Subiekta.
- **Zakres:** `agent/` (usługa w Pythonie: źródło jako port, `FakeSubiekt`, paczki, ponawianie, pamięć „dokąd wysłałem”), klocek `bridge` (token usługi, przyjęcie paczki, poczekalnia, stan „od kiedy nie ma danych”).
- **Poza zakresem:** prawdziwy odczyt Subiekta i SeKaFi, instalator usługi Windows, zapis do Subiekta.
- **Obszar:** `agent/`, `backend/apps/bridge/`.
- **Zależy od:** 0.4.
- **Człowiek:** nie.
- **Dokument:** `08-integracje.md` §2.
- **KA:**
  1. Paczka wysłana dwa razy zapisuje się raz.
  2. Po przerwie w sieci program wysyła zaległe paczki w kolejności.
  3. Zły albo wycofany token daje 401 i zdarzenie; token nie pojawia się w logach.
  4. Paczka w nieznanej wersji formatu jest odrzucana z czytelnym błędem i nie psuje kolejnych.
  5. Program loguje liczby i błędy, nie treść rekordów (test na logach).
  6. `security-reviewer` nie zgłasza uwag blokujących.
  7. Token usługi jest w bazie tylko jako skrót, osobny dla każdego komputera; połączenie wymaga poprawnego certyfikatu.

### 0.8–0.13 Próby techniczne
Każda próba to skill `/spike`. Pytania są w `08-integracje.md` §3. Wynik to raport w `docs/spikes/` z werdyktem i propozycją zmian w dokumentacji.

| Krok | Próba | Człowiek musi dać | Blokuje |
|---|---|---|---|
| 0.8 | Subiekt GT: odczyt | kopię bazy, wersję Subiekta | 1.2 (część importu) |
| 0.9 | Sfera: ZK, zaliczka, WZ | potwierdzenie licencji, kopię bazy, dostęp do bramki testowej KSeF | falę 3 |
| 0.10 | SeKaFi: odczyt | kopię bazy albo eksport, odpowiedź producenta | falę 3 |
| 0.11 | Poczta: jedna skrzynka | testową skrzynkę | falę 2 |
| 0.12 | KSeF: odczyt faktur zakupu | dostęp do środowiska testowego | falę 2 |
| 0.13 | Pliki hurtowni | trzy prawdziwe pliki | falę 1B |

- **Status każdej:** czeka na Krystiana
- **Obszar:** `spikes/<id>-…/`, `docs/spikes/`.
- **KA wspólne:** raport odpowiada na każde pytanie dowodem; werdykt „tak”, „tak z ograniczeniem” albo „nie”; żadne dane z próby nie są w repozytorium; zmiany w dokumentacji są zaproponowane w tym samym PR.

Bez materiałów od Krystiana sesja nie zaczyna próby: zapisuje w `16-otwarte-kwestie.md`, czego potrzebuje, i bierze inny krok.

### 0.14 Odbiór fali 0
- **Status:** do zrobienia
- **Zależy od:** 0.1–0.7. Próby 0.8–0.13 nie blokują odbioru; raport mówi, które są zrobione.
- **KA:** raport `docs/odbiory/fala-0-odbior.md` według skilla `/odbior`; liczby CI; lista tego, co czeka na Krystiana.

### 0.15 Obrazy i staging na VPS
- **Status:** do zrobienia
- **Cel:** zespół ogląda system w telefonie na długo przed produkcją, a wdrożenie jest sprawdzone, zanim zależy od niego firma.
- **Zakres:** obrazy produkcyjne backendu i frontendu (bez root), `infra/vps/` (plik stosu z limitami pamięci dla `staging` i `prod`, kontener wejściowy, `deploy.sh`, `backup.sh`, `restore.sh`, przykład zmiennych bez wartości), workflow budujący obrazy po scaleniu do `main`, instrukcja krok po kroku dla Krystiana.
- **Z kroku 1.16:** obraz backendu potrzebuje Pango z `pangoft2`, fontconfig, HarfBuzz i HarfBuzz-Subset oraz zapisywalnego `/tmp` (`tmpfs`), bo bez nich nie powstanie PDF oferty (ADR 0018). Budowa obrazu robi próbny wydruk.
- **Poza zakresem:** łączenie się z serwerem, prawdziwe sekrety, DNS, wpis hosta we wspólnym Nginx (PR w repozytorium stron), automatyczne wdrożenie.
- **Obszar:** `infra/vps/`, `backend/Dockerfile`, `frontend/Dockerfile`, jeden nowy workflow.
- **Zależy od:** 0.6. Nie blokuje 0.14 ani fali 1A.
- **Człowiek:** tak: zgoda na PR (lista „stop”), pomiar serwera, uruchomienie skryptu, K12.
- **Dokument:** `20-wdrozenie-vps.md`, ADR 0010.
- **KA:**
  1. Cały stos `prod` wstaje lokalnie z gotowych obrazów, z limitami pamięci, i odpowiada na `health` przez kontener wejściowy.
  2. Baza i Redis nie mają portów na hoście; do sieci zewnętrznej należy tylko kontener wejściowy (test na pliku stosu).
  3. `deploy.sh` cofa do poprzedniego commita; próba lokalna opisana w PR.
  4. `backup.sh` i `restore.sh`: odtworzona baza ma te same liczby rekordów (test lokalny).
  5. W repozytorium i obrazach nie ma adresu serwera ani sekretu.
  6. Kontenery działają bez root, z systemem plików tylko do odczytu, bez dodatkowych uprawnień i bez dostępu do gniazda Dockera (test na pliku stosu).
  7. Obrazy bazowe są przypięte skrótem, a skan nie pokazuje podatności krytycznych, które mają poprawkę.

---

## Fala 1A. Serce

Najpierw pierwsza część (1.1–1.10): Klienci, Sprawy, Szybki zapis, ekran Dziś. Potem Oferty (1.12–1.18). Domena pieniędzy i katalog (1.12, 1.13) nie zależą od pierwszej części i mogą powstawać równolegle. Ekrany ofert (1.17, 1.18) czekają na odbiór pierwszej części.

### 1.1 Klienci: model i czynności
- **Status:** zakończony (PR #45, #46)
- **Cel:** jedna karta klienta z historią i bez podwójnych wpisów.
- **Zakres:** `Customer`, `Address`, `Contact`, `Consent`, `ExternalRef`, `DuplicateCandidate`; czynności: utwórz, zmień, przypisz opiekuna, dodaj osobę, zapisz i cofnij zgodę, scal, zarchiwizuj; zapytania: karta, lista z filtrami, oś czasu; wykrywanie podwójnych; pole „kto polecił”.
- **Poza zakresem:** GUS, import, ekrany.
- **Obszar:** `backend/apps/customers/`.
- **Zależy od:** 0.5.
- **Dokument:** `06-klienci-sprawy.md` §1, `04-model-danych.md` §3.
- **KA:**
  1. NIP z błędną sumą kontrolną jest odrzucany; NIP zapisuje się bez kresek.
  2. Drugi klient z tym samym NIP, telefonem albo e-mailem tworzy `DuplicateCandidate`, nie błąd.
  3. Scalenie przenosi osoby, adresy, odniesienia i zdarzenia; stara karta przekierowuje; czynność jest odwracalna do czasu kolejnej zmiany karty docelowej.
  4. Zgoda ma kanał, cel, datę i źródło; cofnięcie nie usuwa historii.
  5. Osoba bez dostępu do linii klienta nie widzi karty ani na liście, ani po identyfikatorze.
  6. Lista 50 klientów wykonuje stałą liczbę zapytań (limit w teście).
  7. Trzy testy fundamentu dla każdej czynności.

### 1.2 Klienci: GUS i import z Subiekta
- **Status:** do zrobienia
- **Cel:** karty wypełniają się same: z GUS po NIP i z Subiekta przez program w firmie.
- **Zakres:** port `CompanyRegistry` z adapterem BIR1 i `FakeGus`; przyjęcie kontrahentów z poczekalni `bridge`: dopasowanie po NIP i `ExternalRef`, pola prowadzone przez Subiekta, lista różnic i podwójnych do decyzji; raport z importu.
- **Poza zakresem:** historia zakupów (fala 2), zapis do Subiekta.
- **Obszar:** `backend/apps/customers/` (import, infrastruktura), `agent/` (mapowanie kontrahentów).
- **Zależy od:** 1.1, 0.7. Prawdziwe mapowanie tabel wymaga raportu z 0.8; bez niego krok kończy się na kontrakcie paczki i `FakeSubiekt`.
- **Człowiek:** częściowo: klucz GUS i raport 0.8.
- **Dokument:** `08-integracje.md` §2–4.
- **KA:**
  1. Niedostępny GUS nie blokuje zapisu klienta; odpowiedź jest pamiętana z datą.
  2. Import nigdy nie zmienia opiekuna, osób ani notatek; zmienia tylko pola prowadzone przez Subiekta.
  3. Ponowny import tych samych danych nie tworzy żadnej zmiany ani zdarzenia.
  4. Dwóch kontrahentów z tym samym NIP trafia na listę do decyzji, nie do scalenia automatycznego.
  5. Raport importu podaje liczby: nowe, zaktualizowane, bez zmian, do decyzji, odrzucone z powodem.

### 1.3 Klienci: lista i karta (ekran)
- **Status:** w toku (PR #55, #57; ekrany gotowe, KA 1 zamknie krok 1.2, bo nazwa z samego NIP wymaga danych z GUS)
- **Cel:** karta, z której każdy pracownik rozmawia z klientem, jakby znał go od lat.
- **Zakres:** lista z wyszukiwaniem i filtrami według planszy `Klienci`, karta według `Klient` (telefon: `T-Klienci`, `T-Klient`), nowy klient według `NowyKlient` (NIP, dane z GUS, osoba, opiekun, linie, źródło), osoby, zgody, podwójne karty według `Duplikaty`.
- **Poza zakresem:** sprzęt, zakupy, zaległości, zaproszenie do Strefy (pól nie ma na ekranie).
- **Obszar:** `frontend/src/features/customers/`, `frontend/src/app/(zespol)/(panel)/klienci/`.
- **Zależy od:** 1.1, 0.6.
- **Dokument:** `06-klienci-sprawy.md` §1, `17-wyglad.md`.
- **KA:**
  1. Dodanie firmy po NIP zajmuje jedno pole i jedno potwierdzenie.
  2. Ostrzeżenie o podwójnej karcie pokazuje obie karty obok siebie i trzy decyzje: ta sama, osobna, później.
  3. Telefon i e-mail są klikalne; telefon wyświetla się po polsku.
  4. Stany: pusty, ładowanie, błąd, brak sieci, brak prawa mają własny tekst.
  5. Zrzuty 1440 i 390 px porównane z `Klient`, `NowyKlient`, `Duplikaty`; różnice opisane w PR.

### 1.4 Sprawy: model, procesy, czynności
- **Status:** zakończony (PR #52, #53)
- **Cel:** każda sprawa ma opiekuna, etap i następny krok.
- **Zakres:** `Pipeline`, `Stage`, `StageGate` z danymi startowymi czterech linii, `Case`, `OutcomeReason`; czynności: utwórz, zmień etap, przypisz, ustaw następny krok, zanotuj pierwszą odpowiedź, zamknij, otwórz ponownie; numeracja; termin obiecanej odpowiedzi.
- **Poza zakresem:** ekrany, zadania, poczta.
- **Obszar:** `backend/apps/cases/`.
- **Zależy od:** 1.1.
- **Dokument:** `06-klienci-sprawy.md` §2.
- **KA:**
  1. Sprawa otwarta bez opiekuna albo bez następnego kroku z terminem nie zapisuje się. Wyjątek: nowa sprawa „do wzięcia” (`06-klienci-sprawy.md` §2). Gdy dwie osoby naraz klikną „Biorę”, opiekunem zostaje jedna, a druga widzi, kto wziął.
  2. Zmiana etapu bez spełnionego warunku jest odrzucana z komunikatem, czego brakuje.
  3. Zamknięcie bez wyniku i powodu jest odrzucane.
  4. Termin odpowiedzi liczy się w godzinach pracy z ustawień linii (przypadki z `workdays-working-minutes.jsonl`).
  5. Dwie sprawy utworzone jednocześnie dostają różne numery.
  6. Dodanie etapu to zmiana danych, bez zmiany kodu (test na danych).
  7. Trzy testy fundamentu dla każdej czynności.

### 1.5 Zadania, Słowo, komentarze, przypomnienia
- **Status:** zakończony (PR #54, #56)
- **Cel:** żadna obietnica nie zależy od pamięci.
- **Zakres:** `Task`, `Promise`, `Comment` ze wzmiankami; reakcje na zdarzenia z tabeli w `06-klienci-sprawy.md` §3; powiadomienia w aplikacji.
- **Poza zakresem:** silnik reguł na ekranie, powiadomienia na telefon.
- **Obszar:** `backend/apps/tasks/`.
- **Zależy od:** 1.4.
- **KA:**
  1. Słowo ma osobę i termin; po terminie pojawia się w zapytaniu „wymaga reakcji” tej osoby.
  2. Każda reakcja na zdarzenie jest idempotentna: zdarzenie doręczone dwa razy tworzy jedno zadanie.
  3. Wzmianka tworzy powiadomienie tylko dla osoby z dostępem do sprawy.
  4. Zadanie „zadzwoń” po wysłaniu oferty wypada po 2 dniach roboczych (przypadki z `workdays-business-days.jsonl`).
  5. Komentarz ma autora, źródło, klienta i klasę danych (element 7 fundamentu).

### 1.6 Sprawy: tablica i lista (ekran)
- **Status:** zakończony (PR #59, #62, #63, #64)
- **Zakres:** tablica etapów z przeciąganiem, lista z filtrami i zapisanymi widokami, karta sprawy z komentarzami, zadaniami i obietnicami, zamknięcie z powodem. Wzór: `Sprawy`, `Sprawa`, `Zadania` (lista zadań; projekty z akceptacją dopiero w fali 1B).
- **Obszar:** `frontend/src/features/cases/`, `frontend/src/features/tasks/`, `frontend/src/app/(zespol)/(panel)/sprawy/`; zapisane widoki także w `backend/apps/cases/`.
- **Zależy od:** 1.4, 1.5, 0.6.
- **KA:**
  1. Przeciągnięcie na etap z niespełnionym warunkiem cofa kartę i mówi, czego brakuje.
  2. Tablica i lista pokazują te same sprawy przy tych samych filtrach.
  3. Wszystko, co robi przeciąganie, da się zrobić klawiaturą.
  4. Zamknięcie wymaga powodu z listy; pole zdania jest opcjonalne.
  5. Zrzuty 1440 i 390 px w PR.

### 1.7 Szybki zapis: szkice
- **Status:** zakończony (PR #65, #66, #67)
- **Cel:** zapis sprawy w kilka sekund, bez wymaganych pól.
- **Zakres:** `Draft`, załączniki, rozpoznanie bez AI (NIP, znany telefon), lista „Do uzupełnienia”, przekazanie, dokończenie jako klient, sprawa albo zadanie, odrzucenie z powodem, przypomnienia.
- **Poza zakresem:** odczyt zdjęć i nagrań przez AI, skrót Siri, zapis mailem.
- **Obszar:** `backend/apps/capture/`.
- **Zależy od:** 1.4, 1.5.
- **Dokument:** `06-klienci-sprawy.md` §4.
- **KA:**
  1. Szkic z samym numerem telefonu zapisuje się.
  2. Ten sam identyfikator z urządzenia wysłany dwa razy tworzy jeden szkic.
  3. Dokończenie woła czynności klocków `customers` i `cases`, nie pisze do ich tabel.
  4. Szkic nie znika: jedyne stany końcowe to dokończony i odrzucony z powodem.
  5. Szkic starszy niż 3 dni jest w zapytaniu dla właścicieli systemu.

### 1.8 Szybki zapis: ekran i kolejka bez zasięgu
- **Status:** zakończony (PR #71, #73, #74)
- **Zakres:** przycisk „Szybko” dostępny z każdego ekranu, ekran zapisu na telefon (wzór: `T-Zapis`), wejście z paska u góry („Nowa sprawa: …”), kolejka w przeglądarce na czas braku sieci, lista „Do uzupełnienia”, instalacja panelu na ekranie telefonu (manifest, ikony).
- **Obszar:** `frontend/src/features/capture/`, `frontend/src/app/(zespol)/(panel)/szybko/`, przyciski w `frontend/src/features/shell/` i `command-bar/`, pozycja w menu w `backend/apps/capture/permissions.py`.
- **Zależy od:** 1.7, 0.6.
- **KA:**
  1. Od dotknięcia przycisku do zapisanego szkicu z tekstem: najwyżej 3 dotknięcia.
  2. Bez sieci szkic trafia do kolejki, a po powrocie sieci wysyła się sam, raz.
  3. Kolejka przetrwa zamknięcie karty przeglądarki.
  4. Zdjęcie robione aparatem telefonu dołącza się do szkicu.
  5. Zrzuty 390 px w PR.

### 1.9 Ekran Dziś
- **Status:** zakończony (PR #75, #79)
- **Cel:** ekran mówi słowami, komu i w czym trzeba dziś pomóc.
- **Zakres:** domena pilności, zapytanie „Dziś” złożone z `cases`, `tasks`, `capture`, karta najpilniejszej sprawy, kolejka i lista, pasek „Wymaga reakcji”, stan „wszystko załatwione”, widok osoby i firmy dla właścicieli, widok telefonu z jedną sprawą i jednym przyciskiem.
- **Poza zakresem:** układanie pulpitu, kafelki innych modułów, wyniki sprzedaży.
- **Obszar:** `backend/apps/today/`, zapytania `application/day.py` w `cases`, `tasks` i `capture`, `frontend/src/features/today/`, `frontend/src/app/(zespol)/(panel)/dzis/`.
- **Zależy od:** 1.5, 1.7, 0.6.
- **Dokument:** `06-klienci-sprawy.md` §5, `17-wyglad.md` §6.
- **KA:**
  1. Pilność liczy domena; tabela przypadków w teście odpowiada `17-wyglad.md` §6.
  2. Ekran nie pokazuje kwot, zysku ani liczby ofert.
  3. Jedna karta główna, najwyżej cztery kafle, reszta w liście; czytnik ekranu dostaje jedną listę w tej samej kolejności.
  4. Paska „Wymaga reakcji” nie da się ukryć ani wyłączyć.
  5. Zrzuty porównane z `Main`, `T-Dzis`, `Teren`. Kafle z kwotami z planszy `Main` nie wchodzą w tej fali.

### 1.10 Pierwsza część: wyszukiwarka, dane ćwiczebne, odbiór
- **Status:** czeka na Krystiana (PR #81, #82, #83, #84, #85, #86; ścieżka z `docs/odbiory/fala-1a-pierwsza-czesc.md`, a KA 2 zamknie krok 1.2, bo ścieżka 3 idzie bez GUS)
- **Cel:** pierwsza część działa od zapisu szkicu do zamkniętej sprawy.
- **Zakres:** pasek u góry według `22-pasek.md` (klienci, sprawy, szkice i polecenia oznaczone krokiem 1.10), pełne dane ćwiczebne, ścieżki e2e 2 i 3, raport `docs/odbiory/fala-1a-pierwsza-czesc.md`.
- **Obszar:** `backend/core/search/` i `backend/core/command/` (prowadzący), `frontend/src/features/command-bar/`, `frontend/e2e/`.
- **Zależy od:** 1.2, 1.3, 1.6, 1.8, 1.9.
- **Człowiek:** tak: Krystian przechodzi ścieżkę z raportu i zapisuje uwagi. Do tego czasu kroki 1.17 i 1.18 nie ruszają.
- **KA:**
  1. Szukanie znajduje klienta mimo literówki i braku polskich znaków; nie zwraca rekordów bez prawa.
  2. Ścieżki e2e 2 i 3 przechodzą.
  3. `make seed` daje co najmniej 30 zmyślonych klientów, 40 spraw w różnych etapach i 10 szkiców.
  4. Raport ma listę kliknięć na 10 minut i wynik `make check` oraz `make e2e`.
  5. Wszystkie przypadki z `shared/test-vectors/commands.jsonl` przechodzą, w tym odmiana nazw i daty liczone od zegara `Clock`.
  6. Polecenie bez prawa i nieistniejący klient dają tę samą odpowiedź; treść z paska nie trafia do logów.
  7. Polecenie zapisuje się dopiero po Enterze na pokazanej propozycji; czynność odwracalna ma „Cofnij”.

### 1.11 Cienki przekrój AI
- **Status:** zakończony (PR #88, #89)
- **Cel:** dowód, że fundament AI działa, zanim powstanie jakakolwiek funkcja AI.
- **Zakres:** `Proposal`, klocek `ai_gateway` w najprostszej wersji (port, `FakeAi`, filtr klas danych, zapis wywołania, limit, wyłącznik), przepływ z `10-ai-fundament.md` §5, zestaw 20 zmyślonych maili, testy fundamentu 2, 5, 6, 8 i 10.
- **Poza zakresem:** ekran dla zespołu, prawdziwa skrzynka, prawdziwe dane.
- **Obszar:** `backend/apps/ai_gateway/`, `backend/core/` (`Proposal`, prowadzący), `backend/tests/fundamentals/`.
- **Zależy od:** 1.4.
- **Człowiek:** nie. Uruchomienie z prawdziwym modelem robi Krystian ręcznie.
- **KA:**
  1. Przyjęcie propozycji woła tę samą czynność `cases.create` co ekran; zdarzenie mówi, że sprawcą był człowiek na podstawie propozycji.
  2. Pole „nigdy dla AI” i pole bez klasy nie pojawiają się w treści wysłanej do modelu.
  3. Mail testowy z ukrytym poleceniem nie wywołuje żadnej czynności.
  4. Zamiana adaptera modelu nie zmienia żadnego pliku poza `ai_gateway`.
  5. Przy pustym dostawcy wszystkie testy CRM przechodzą.
  6. Po przekroczeniu limitu bramka odmawia, a CRM działa.

### 1.12 Katalog i Cennik usług
- **Status:** zakończony (PR #49, #50, #51)
- **Zakres:** `Product`, `PurchasePrice` z historią, `ServiceItem`, `Bundle`; normalizacja EAN; import katalogu startowego z pliku; szukanie produktu; ekran katalogu i cennika (wzór cennika: `Cennik`).
- **Poza zakresem:** cenniki hurtowni, towary z Subiekta.
- **Obszar:** `backend/apps/catalog/`, `frontend/src/features/catalog/`.
- **Zależy od:** 0.5 (backend), 0.6 (ekran).
- **Człowiek:** częściowo: plik katalogu z prokombiznes.pl i stawki cennika. Bez nich dane ćwiczebne.
- **Dokument:** `07-oferty.md` §2.
- **KA:**
  1. Nowa cena zakupu nie nadpisuje starej; zapytanie „cena na dzień” zwraca właściwą.
  2. EAN z błędną cyfrą kontrolną jest oznaczany, nie odrzucany po cichu; dwa produkty mogą mieć ten sam EAN.
  3. Usługa ma cenę, koszt, czas i linię; zmiana stawki tworzy nowy wpis z datą.
  4. Import pliku jest powtarzalny: drugi import nie tworzy duplikatów.

### 1.13 Oferty: pieniądze
- **Status:** zakończony (PR #44)
- **Cel:** jedno miejsce, które liczy sumy, zysk i ostrzeżenia.
- **Zakres:** `apps/offers/domain/pricing.py`: pozycja, sumy dla obu sposobów liczenia, zysk, marża, narzut, cena z zakupu, ostrzeżenia dla wystawcy.
- **Poza zakresem:** modele, API, ekrany.
- **Obszar:** `backend/apps/offers/domain/`, `shared/test-vectors/` (tylko dopisywanie).
- **Zależy od:** 0.2.
- **Dokument:** `07-oferty.md` §3, ADR 0003.
- **KA:**
  1. Wszystkie przypadki z `money-totals.jsonl`, `money-profit.jsonl` i `money-price-from-cost.jsonl` przechodzą.
  2. Pokrycie pliku: 100% gałęzi. Brak importów spoza biblioteki standardowej i `core.domain`.
  3. Testy własności: suma brutto równa się netto plus VAT dla każdej stawki; kolejność pozycji nie zmienia sum.
  4. Ostrzeżenie „cena poniżej zakupu” ma przypadek grosz poniżej, równo i grosz powyżej.

### 1.14 Oferty: model, wersje, numeracja, stany
- **Status:** zakończony (PR #68, #69, #70, #72)
- **Zakres:** `Offer`, `OfferVersion`, `OfferVariant`, `OfferLine`; czynności: utwórz, edytuj wersję, przelicz (podgląd), kopiuj dla innego klienta, oznacz wysłaną, nowa wersja, „Klient bierze”, odrzucona, wygaśnięcie; numeracja; `version` do edycji równoległej.
- **Obszar:** `backend/apps/offers/`.
- **Zależy od:** 1.13, 1.12, 1.4.
- **Dokument:** `07-oferty.md` §4.
- **KA:**
  1. Wersji wysłanej nie da się zmienić żadną czynnością ani przez API.
  2. Zmiana produktu w katalogu nie zmienia istniejącej pozycji.
  3. Dwie oferty tej samej linii zapisane jednocześnie mają różne numery.
  4. Zapis ze starym `version` daje 409 i aktualny stan.
  5. Osoba bez prawa `offers.view_cost` nie dostaje pól kosztu w żadnej odpowiedzi.
  6. „Klient bierze” oznacza sprawę jako wygraną i zapisuje `offer.accepted`.
  7. Trzy testy fundamentu dla każdej czynności.

### 1.15 Oferty: zatwierdzanie, czas do decyzji, praca we dwóch
- **Status:** zakończony (PR #76, #77, #78, #80; zegar podpięty w PR #94; resztę KA 1 domyka KA 6 kroku 1.16)
- **Zakres:** `Approval`, `ApprovalDelegate`, `UnapprovedSend`, `OfferMember`, `OfferComment`; czynności: weź ofertę, dołącz, oddaj prowadzenie, wyślij do szefa, cofnij, zatwierdź, zatwierdź i wyślij, odeślij do poprawy, „nie ma mnie”, wyślij bez szefa; unieważnienie po zmianie; licznik i powiadomienia według „Czas do decyzji” w `07-oferty.md` §3; reakcje: zadanie „zadzwoń”, zadanie 3 dni przed końcem ważności; pole „tańsze wyjście”.
- **Poza zakresem:** progi marży, kwoty i rabatu (ADR 0016); automatyczne wysyłanie; WebSockety.
- **Obszar:** `backend/apps/offers/`, `backend/apps/tasks/` (odbiorcy zdarzeń ofert).
- **Zależy od:** 1.14, 1.5.
- **Dokument:** `07-oferty.md` §3 i §4, ADR 0016.
- **Podział na PR:** (a) zatwierdzanie i zastępstwo, (b) wysłanie bez szefa i licznik, (c) prowadzący, pomagający i zapis per pozycja, (d) powiadomienia i przypomnienia.
- **KA:**
  1. Bez zatwierdzenia bieżącej wersji API odrzuca wysłanie, publiczny link i czysty PDF pełnej oferty. Test w `backend/tests/security/` sprawdza każdą z tych trzech dróg. **Spełnione częściowo:** przez API sprawdzamy oznaczenie jako wysłana, bo linku i PDF jeszcze nie ma; dla nich test sprawdza samą funkcję, którą muszą wywołać. Resztę domyka KA 6 kroku 1.16.
  2. Zatwierdza tylko osoba z prawem `offers.approve` albo zastępca w dniach zastępstwa; czynność jest `human_only`. Dzień po końcu zastępstwa jest odmowa.
  3. Wysłanie bez szefa wymaga prawa `offers.send_unapproved` i niepustego powodu; czynność jest `human_only`. W tej samej transakcji powstaje wpis i zlecenie powiadomienia właściciela.
  4. Żadne zadanie okresowe nie wysyła oferty. Test przesuwa zegar za termin i sprawdza, że oferta nadal jest „u szefa”.
  5. Licznik ma przypadki: połowa czasu, 15 i 5 minut przed terminem, po terminie, termin krótszy niż 15 minut, termin przechodzący przez noc i weekend.
  6. Zmiana pozycji, ceny, rabatu, ważności albo warunków po zatwierdzeniu unieważnia je i zapisuje, co się zmieniło. Zmiana notatki wewnętrznej go nie rusza.
  7. „Do poprawy” wymaga uwagi. Oferta u szefa nie daje się edytować przez zespół; prowadzący może ją cofnąć. Decyzja właściciela i wysłanie bez szefa kliknięte naraz dają jeden wynik i jedno wysłanie.
  8. Gdy dwie osoby naraz klikną „Biorę”, prowadzącym zostaje jedna, a druga widzi, kto wziął.
  9. Dwie osoby zmieniają różne pozycje naraz i obie zmiany zostają. Ta sama pozycja: druga osoba dostaje konflikt z obiema wartościami.
  10. Osoba bez prawa `offers.view_cost` widzi bez kwot tylko te ostrzeżenia, które nie zależą od wpisanej ceny. O cenie poniżej zakupu nie dowiaduje się nigdy (założenie do decyzji, `16`, S64).
  11. Każde powiadomienie doręczone dwa razy pokazuje się raz.

### 1.16 Oferty: PDF, podgląd z linku, treść maila
- **Status:** zakończony (PR #94, #95, #97, #99, #101, #102)
- **Zakres:** port `PdfRenderer` z adapterem WeasyPrint i atrapą, szablon w barwach linii, publiczny serializer, podgląd oferty pod tokenem z terminem i kodem QR, treść maila z szablonu, port `Mailer` z adapterem SMTP i atrapą.
- **Z kroku 1.15:** publiczny link i czysty PDF wywołują `require_ready_for_customer` (`apps/offers/application/leaving.py`), a `backend/tests/security/test_offer_leaving.py` dostaje próbę każdej z tych dróg przez API. „Zatwierdź i wyślij” wysyła wtedy także maila.
- **Poza zakresem:** przycisk „Akceptuję” (fala 2), pełna poczta.
- **Obszar:** `backend/apps/offers/` (PDF, publiczne API), `frontend/src/app/(strefa)/oferta/`.
- **Zależy od:** 1.14.
- **Dokument:** `07-oferty.md` §5, `.claude/rules/public-api.md`.
- **KA:**
  1. Tekst gotowego PDF i odpowiedź publicznego API nie zawierają żadnego pola z listy zakazanych.
  2. Token jest losowy, ma termin i otwiera tylko jedną ofertę; po terminie strona mówi, do kogo zadzwonić.
  3. Dwa tokeny różnych klientów nie dają dostępu do cudzych ofert (test izolacji).
  4. Wysłanie maila jest czynnością `human_only` i wymaga oferty w stanie „gotowa”.
  5. `security-reviewer` nie zgłasza uwag blokujących.
  6. Bez zatwierdzenia bieżącej wersji API odmawia publicznego linku i czystego PDF pełnej oferty; po zmianie zatwierdzonej oferty odmawia znowu (dokończenie KA 1 z 1.15). Każda z tych dróg ma próbę przez API w `backend/tests/security/test_offer_leaving.py`.

### 1.17 Oferty: lista i edytor (ekran)
- **Status:** do zrobienia
- **Zakres:** lista ofert z etapami i prowadzącym według `Oferty`, edytor według `OfertaEdytor` z obecnością drugiej osoby i rozmową, decyzja właściciela z licznikiem według `OfertaSzef` i `T-Zgoda`, wysłanie bez szefa według `OfertaEdytor` i `T-BezSzefa`, podgląd dla klienta `P-Oferta`, telefon `T-Oferty`; pozycje z katalogu i cennika, oba układy, bloki szablonu. Komunikaty według `OfertaObieg`.
- **Z kroku 1.16:** okno wysłania z mailem (`GET` i `POST …/versions/{numer}/mail`, pole `mail` przy wysłaniu), a bez skrzynki przyciski „Kopiuj treść” i „Kopiuj link”; wcześniejsze maile z wynikiem przy wersji.
- **Z kroku 1.15:** obecność na ekranie (kto jest w ofercie i którą pozycję zmienia) powstaje razem z ekranem; backend daje prowadzącego, pomagających i zapis per pozycja.
- **Obszar:** `frontend/src/features/offers/`, `frontend/src/app/(zespol)/(panel)/oferty/`.
- **Zależy od:** 1.14, 1.15, 1.16, 0.6, **odebrana pierwsza część (1.10)**.
- **KA:**
  1. Sumy na ekranie pochodzą z odpowiedzi serwera; w kodzie ekranu nie ma działań na kwotach (reguła lint).
  2. Wpisanie ceny netto albo brutto odświeża drugą po odpowiedzi serwera.
  3. Panel „To widzimy my” znika z drzewa strony dla osoby bez prawa do kosztów.
  4. Decyzja z telefonu: jedno dotknięcie „Zatwierdź i wyślij”; „Do poprawy” prosi o uwagę.
  5. Zrzuty porównane z `Oferty` i `OfertaEdytor`. Plansza liczy kwoty w przeglądarce tylko pokazowo: u nas liczy serwer.
  6. Zmiana drugiej osoby pojawia się najpóźniej po 5 sekundach, bez utraty tego, co właśnie wpisuję.

### 1.18 Szybka oferta przy ladzie
- **Status:** do zrobienia
- **Zakres:** jeden ekran według `07-oferty.md` §6 i `SzybkaOferta`, tryb klienta, porównanie do trzech modeli, wydruk A4, pomiar kroków.
- **Obszar:** `frontend/src/features/quick-offer/`, `frontend/src/app/(zespol)/(panel)/szybka-oferta/`, `backend/apps/offers/` (czynności szybkiej oferty).
- **Zależy od:** 1.17.
- **KA:**
  1. Od wybrania produktu do wydruku: bez zmiany ekranu.
  2. W trybie klienta w drzewie strony nie ma zakupu, zysku ani hurtowni (ścieżka e2e 5).
  3. Skan kodu kreskowego czytnikiem działającym jak klawiatura znajduje produkt.
  4. „Rozwiń” otwiera tę samą ofertę w pełnym edytorze i zmienia jej rodzaj na pełną.
  5. Każdy krok zapisuje zdarzenie pomiarowe bez danych osobowych.
  6. Szybka oferta wychodzi bez zatwierdzenia, a właściciel widzi ją na liście najpóźniej po 5 sekundach. Po „Rozwiń” wysłanie wymaga zatwierdzenia.
  7. Cena poniżej zakupu wymaga potwierdzenia sprzedawcy i jest oznaczona u właściciela.

### 1.19 Pulpit ról i porządki przed odbiorem
- **Status:** do zrobienia
- **Zakres:** stanowiska według `17-wyglad.md` §4: układ menu i ekran startowy złożony z istniejących ekranów (bez przeciągania kafli: to fala 1B), tryb ćwiczebny (wyraźne oznaczenie danych ćwiczebnych), przegląd uwag z przycisku „Uwaga”, dostępność i teksty wszystkich ekranów, usunięcie martwego kodu.
- **Obszar:** `frontend/`, drobne poprawki w klockach (pojedynczo, po kolei).
- **Zależy od:** 1.9, 1.17.
- **KA:** każda rola startowa ma układ; test dostępności przechodzi na wszystkich ekranach 1A; brak `TODO` bez numeru zgłoszenia.

### 1.20 Odbiór fali 1A
- **Status:** do zrobienia
- **Zależy od:** wszystkie kroki 1A.
- **Człowiek:** tak.
- **KA:** ścieżki e2e 4–6 przechodzą; raport `docs/odbiory/fala-1a-odbior.md` według `/odbior`; mediana CI poniżej 5 minut; lista bramek z `09-bezpieczenstwo-rodo.md` §1 z oznaczeniem, które spełnia kod. Próba ataku na lokalnym stosie (OWASP ZAP i lista OWASP Top 10:2025) bez otwartych uwag wysokich; raport szczegółowy zostaje w `prywatne/`, w repozytorium tylko wynik.

Warunek biznesowy przejścia dalej nie należy do kodu: przez 2 tygodnie wszystkie nowe oferty wychodzą z systemu.

---

## Fala 1E. E-sklep

Dokument: `23-e-sklep.md`. Rusza po odbiorze fali 1A. Etap 1E-1 przydaje się od razu, bo obsługuje też zamówienia z Allegro. Etapy 1E-2 i dalsze idą równolegle z budową repozytorium `prokom-sklep` (tabela „Sklep i CRM” w jego planie).

Kolejność i zakres to propozycja z 1.01.2027. Zmiana jest na liście „stop”.

### 1E.1 Zamówienia sklepu i Allegro
- **Status:** do zrobienia
- **Cel:** jedno miejsce na zamówienia zamiast arkusza, z jednym następnym krokiem i zyskiem.
- **Zakres:** klocek `eshop`, `ShopOrder` z kopią pozycji, etapy, ręczne dodanie zamówienia z Allegro, lista i tablica, karta zamówienia, zysk przewidywany, połączenie z klientem i sprawą, uprawnienia, przełącznik modułu, prosty pulpit.
- **Poza zakresem:** wiadomość do handlowca, połączenie ze sklepem, faktury.
- **Obszar:** `backend/apps/eshop/`, `frontend/src/features/eshop/orders/`.
- **Zależy od:** 1.20.
- **Człowiek:** tak: E4, E5.
- **Dokument:** `23` §1–§4, §6, §9. Plansze: `ES-Start`, `ES-Zamowienia`, `ES-Zamowienie`.
- **KA:**
  1. Zysk zgadza się z 20 przypadkami w wektorach, z kurierem i prowizją, osobno narzut i marża.
  2. Osoba bez `eshop.profit.view` nie dostaje zakupu ani zysku w żadnej odpowiedzi API, także w eksporcie i na osi czasu.
  3. Etap idzie tylko do przodu; cofnięcie wymaga powodu i zostaje w dzienniku.
  4. To samo zamówienie z Allegro dodane drugi raz ostrzega po numerze.
  5. Zmiana produktu lub ceny po zapisaniu nie zmienia zamówienia.
  6. Karta klienta pokazuje zakup obok ofert i napraw.

### 1E.2 Wiadomość do handlowca
- **Status:** do zrobienia
- **Cel:** gotowa, sprawdzona wiadomość w jednym kliknięciu, bez przepisywania adresów.
- **Zakres:** `SupplierRequest`, wzór w ustawieniach, kontrola przed wysłaniem, łączenie kilku zamówień, „Wysłałem”, wklejona odpowiedź, przypomnienie, „nie ma towaru”.
- **Poza zakresem:** wysyłanie przez system.
- **Obszar:** `backend/apps/eshop/`, `frontend/src/features/eshop/supplier/`.
- **Zależy od:** 1E.1.
- **Człowiek:** tak: E3; treść wzoru i stopki wpisuje Krystian w ustawieniach.
- **Dokument:** `23` §5. Plansze: `ES-Handlowiec`, `T-ES-Handlowiec`.
- **KA:**
  1. Trzy zamówienia dają jedną wiadomość z trzema blokami i jedną stopką, zgodną znak w znak ze wzorem testowym.
  2. Zamówienie bez wpłaty nie wchodzi do wiadomości.
  3. Etap zmienia dopiero „Wysłałem”; drugie kliknięcie niczego nie powtarza.
  4. Wiadomość nie zawiera e-maila klienta, ceny sprzedaży ani zysku.
  5. Cisza liczy się w godzinach pracy firmy i zakłada pozycję na „Dziś”.
  6. W kodzie i testach nie ma nazwy hurtowni ani prawdziwego wzoru.

### 1E.3 Wysyłki i okno dostawy
- **Status:** do zrobienia
- **Zakres:** okno 3–5 dni roboczych, ręczne etapy, lista „kto kiedy dostanie”, opóźnienia, prośby o odbiór starego sprzętu.
- **Obszar:** `backend/apps/eshop/`, `frontend/src/features/eshop/shipping/`, `shared/test-vectors/delivery_window.jsonl`.
- **Zależy od:** 1E.1.
- **Człowiek:** E6.
- **Dokument:** `23` §4. Plansze: `ES-Wysylki`, `T-ES-Zamowienie`.
- **KA:** wektory okna dostawy identyczne z repozytorium sklepu; minięty termin zakłada sprawę raz; prośba o stary sprzęt ma osobę i termin; kilka zamówień zmienia etap jednym ruchem i każde ma własny wpis w dzienniku.

### 1E.4 Oferta hurtowni: robot albo plik
- **Status:** do zrobienia
- **Cel:** aktualne zakupy i stany bez ręcznego sprawdzania.
- **Zakres:** `CatalogItem`, punkt przyjmujący paczki, osobny program robota (w `agent/` albo obok, decyzja w kroku), import pliku jako droga zapasowa, przebieg i zatrzymanie, ekran robota.
- **Poza zakresem:** ceny sprzedaży.
- **Obszar:** `backend/apps/eshop/`, `agent/`, `frontend/src/features/eshop/robot/`.
- **Zależy od:** 1E.1.
- **Człowiek:** **tak**: E1. Bez pisemnej zgody powstaje tylko import pliku.
- **Dokument:** `23` §7, `08-integracje.md`. Plansza: `ES-Robot`.
- **KA:**
  1. Paczka z polem spoza listy (zdjęcie, opis) jest odrzucana.
  2. Zero, ujemna cena, zmiana powyżej progu i nagły brak połowy oferty zatrzymują publikację i dają znać.
  3. Cisza robota dłuższa niż limit jest widoczna na pulpicie.
  4. Ten sam plik wczytany drugi raz niczego nie zmienia.
  5. Hasło do hurtowni nie istnieje w CRM, logach ani repozytorium.
  6. Testy działają na zmyślonych plikach; robot nie łączy się z hurtownią w CI.

### 1E.5 Ceny i progi
- **Status:** do zrobienia
- **Zakres:** `PriceRule`, przeliczenie, propozycje do decyzji, najmniejszy zysk, zaokrąglenia, historia z `effective_at`, najniższa cena z 30 dni.
- **Obszar:** `backend/apps/eshop/domain/pricing.py`, `frontend/src/features/eshop/prices/`, `shared/test-vectors/`.
- **Zależy od:** 1E.4.
- **Człowiek:** E2, E7; PR na liście „stop”.
- **Dokument:** `23` §6, §7. Plansza: `ES-Ceny`.
- **KA:** wektory `lowest_price.jsonl` identyczne ze sklepem; cena poniżej najmniejszego zysku wymaga prawa i powodu; narzut i marża nazwane na każdym ekranie; zmiana reguły działu pokazuje skutek przed zapisem (ile produktów, ile poniżej progu).

### 1E.6 Produkty i gotowość karty
- **Status:** do zrobienia
- **Zakres:** `ProductContent`, schematy kategorii, źródła parametrów, zdjęcia z podstawą użycia, etykieta, producent, gotowość, dodawanie po EAN, szkic opisu z AI.
- **Obszar:** `backend/apps/eshop/`, `frontend/src/features/eshop/products/`.
- **Zależy od:** 1E.4; wnioski z próby 0.9 w repozytorium sklepu.
- **Człowiek:** nie.
- **Dokument:** `23` §8. Plansze: `ES-Produkty`, `ES-Produkt`.
- **KA:** każdy brak ma nazwę i prowadzi do pola; zdjęcie bez podstawy użycia nie pozwala na publikację; AI nie dostaje ceny, zakupu ani hurtowni (test bramki); opis z AI jest szkicem, dopóki człowiek go nie zatwierdzi; lista 1000 produktów otwiera się poniżej 300 ms.

### 1E.7 Połączenie ze sklepem
- **Status:** do zrobienia
- **Cel:** druga strona kontraktu.
- **Zakres:** port `Storefront`, publikacje i polecenia, przyjmowanie zdarzeń, podpis, ponowienia, `offer-check`, porównanie nocne, „Czy sklep działa”, `FakeStorefront`.
- **Obszar:** `backend/apps/eshop/infrastructure/storefront/`, `shared/crm-contract/`.
- **Zależy od:** 1E.5, 1E.6; w repozytorium sklepu 0.3.
- **Człowiek:** tak: sekrety; PR na liście „stop”.
- **Dokument:** `25-kontrakt-sklep.md`.
- **KA:**
  1. Każda wysyłana wiadomość przechodzi test zakazanych nazw: zakup, zysk, marża, cena minimalna, hurtownia, magazyn.
  2. Przykłady z `shared/crm-contract/v1/examples/` przechodzą w obu repozytoriach, a skrót katalogu jest ten sam.
  3. To samo zdarzenie 10 razy daje jedno zamówienie.
  4. Sklep wyłączony na godzinę dostaje potem tylko najnowszą wersję każdego obiektu.
  5. `offer-check` odpowiada poniżej 300 ms.
  6. Zmieniony bajt, stary znacznik, obcy klucz: odmowa i licznik.

### 1E.8 Poczta hurtowni
- **Status:** do zrobienia
- **Zakres:** odczyt wskazanej skrzynki, rozpoznanie „kurier jedzie” i „doręczono” regułami, przypisanie do zamówienia, mail bez pary.
- **Obszar:** `backend/apps/eshop/infrastructure/mailbox/`.
- **Zależy od:** 1E.3, próba 0.11, poczta z fali 2 (jeśli gotowa).
- **Człowiek:** E9.
- **Dokument:** `23` §3, §5. Plansza: `ES-Wysylki`.
- **KA:** 30 zapisanych, zanonimizowanych maili rozpoznanych bez pomyłki typu; niepewny mail trafia do człowieka, nigdy nie zmienia etapu; ten sam mail drugi raz nic nie robi; treść maila nie uruchamia żadnej czynności poza zmianą etapu.

### 1E.9 Płatności i faktury
- **Status:** do zrobienia
- **Zakres:** wpłaty ze sklepu, zwykły przelew do potwierdzenia, faktura z Subiekta przy zamówieniu, faktura hurtowni i prawdziwy zysk, zlecenie zwrotu, korekty, rozjazdy z uzgodnienia.
- **Obszar:** `backend/apps/eshop/`, `frontend/src/features/eshop/payments/`.
- **Zależy od:** 1E.7; dokumenty z Subiekta według wyniku prób 0.8 i 0.9.
- **Człowiek:** E5, E8; PR na liście „stop”.
- **Dokument:** `23` §6, §10. Plansza: `ES-Platnosci`.
- **KA:** zwrot wymaga `eshop.refund`, powodu i nie przekracza wpłaty; zamówienie bez faktury po dniu od dostarczenia jest na liście; po wpisaniu faktury hurtowni zysk zmienia się z „przewidywany” na „rzeczywisty” i pokazuje różnicę; rozjazd z operatorem zakłada sprawę.

### 1E.10 Zwroty i szkody
- **Status:** do zrobienia
- **Zakres:** `ReturnCase`, trzy drogi, terminy, zgłoszenie do hurtowni, odpowiedzi do klienta, rozliczenie z hurtownią.
- **Obszar:** `backend/apps/eshop/`, `frontend/src/features/eshop/returns/`.
- **Zależy od:** 1E.7.
- **Człowiek:** nie.
- **Dokument:** `23` §10. Plansze: `ES-Zwroty`, `T-ES-Zwrot`.
- **KA:** termin właściwy dla drogi liczony modułem kalendarza; uszkodzenie ma gotowe zgłoszenie do hurtowni ze zdjęciami; odpowiedź do klienta nie zawiera słowa „hurtownia”; oświadczenie przysłane mailem wpisuje się z datą wysłania; lista „co nam jeszcze winni” zgadza się z rozliczeniami.

### 1E.11 Rozmowy, zapytania, koszyk od doradcy
- **Status:** do zrobienia
- **Zakres:** pytania o produkt, zapytania o cenę jako sprawy, `AdvisorCart` z rabatem i progiem, link, informacja o otwarciu, telefon do klienta po dwóch dniach.
- **Obszar:** `backend/apps/eshop/`, `frontend/src/features/eshop/conversations/`.
- **Zależy od:** 1E.5, 1E.7.
- **Człowiek:** nie.
- **Dokument:** `23` §3, §6. Plansze: `ES-Rozmowy`, `ES-Koszyk`, `T-ES-Rozmowa`.
- **KA:** rabat poniżej progu wymaga prawa; zysk całości widoczny tylko uprawnionym i nigdy w podglądzie klienta; link ma termin; zmiana ceny zakupu po wysłaniu ostrzega doradcę; duże zapytanie firmy można zamienić w ofertę z klocka `offers` według jego zasad zatwierdzania.

### 1E.12 Promocje, zestawy, kody
- **Status:** do zrobienia
- **Obszar:** `backend/apps/eshop/`, `frontend/src/features/eshop/promotions/`.
- **Zależy od:** 1E.5, 1E.7.
- **Dokument:** `23` §7, `25` §3. Plansza: `ES-Promocje`.
- **KA:** promocja, która nie jest niższa od najniższej ceny z 30 dni, nie daje się zapisać jako promocja; data końca wymagana; ostrzeżenie przy trzeciej takiej samej promocji pod rząd; zysk po rabacie widoczny przed zapisem; do sklepu idzie gotowa kwota rabatu, nigdy powód.

### 1E.13 Wygląd sklepu
- **Status:** do zrobienia
- **Obszar:** `backend/apps/eshop/`, `frontend/src/features/eshop/storefront/`.
- **Zależy od:** 1E.7; w repozytorium sklepu 1.7 i 2.11.
- **Dokument:** `25` §3. Plansza: `ES-Witryna`.
- **KA:** podgląd przed publikacją na komputerze i telefonie; cofnięcie do poprzedniej wersji jednym ruchem; sekcja z niedostępnymi produktami ostrzega; dokument prawny publikuje tylko osoba z prawem, a stara wersja zostaje.

### 1E.14 Zyski, ruch, klienci i opinie
- **Status:** do zrobienia
- **Obszar:** `backend/apps/eshop/`, `frontend/src/features/eshop/results/`.
- **Zależy od:** 1E.9.
- **Człowiek:** nie; koszty stałe wpisuje Krystian.
- **Dokument:** `23` §6. Plansze: `ES-Zyski`, `ES-Ruch`, `ES-Klienci`, `T-ES-Zyski`.
- **KA:** suma zysków z zamówień zgadza się z raportem co do grosza; „zostaje na czysto” pokazuje, co odjęto; raport dla szefa mieści się na jednej stronie; ruch bez zgody klienta nie jest liczony ani zgadywany; negatywna opinia zakłada zadanie.

### 1E.15 Automaty, ustawienia, pulpit
- **Status:** do zrobienia
- **Obszar:** `backend/apps/eshop/`, `frontend/src/features/eshop/automation/`.
- **Zależy od:** 1E.8, 1E.10.
- **Dokument:** `23` §11. Plansze: `ES-Automaty`, `ES-Ustawienia`, `ES-Start`, `T-ES-Start`.
- **KA:** każda reguła ma włącznik, historię i podgląd „co by zrobiła wczoraj”; żadna nie wysyła do handlowca, nie oddaje pieniędzy i nie schodzi poniżej progu (test po całym rejestrze); „Wstrzymaj sprzedaż” zamyka kasę w sklepie w minutę i wymaga powodu; pulpit pokazuje jedną najważniejszą rzecz.

### 1E.16 Odbiór fali 1E
- **Status:** do zrobienia
- **Człowiek:** tak: `/odbior 1E`, 20 zamówień próbnych razem z krokiem 2.14 sklepu.
- **KA:** osoba zastępująca prowadzi jeden dzień sklepu bez pomocy; arkusz zamówień Allegro przestaje być potrzebny.

---

## Fala 5S. Sklep stacjonarny

Dokument: `24-sklep-stacjonarny.md`. Etap 5S-1 nie potrzebuje Subiekta, więc może ruszyć już po odbiorze 1A, także przed 1E. Pozostałe etapy czekają na wynik próby 0.8.

### 5S.1 „Pod ręką” i zadania sklepu
- **Status:** do zrobienia
- **Cel:** zapisać sprawę jednym zdaniem, zanim podejdzie następny klient.
- **Zakres:** pasek działu, rozpoznawanie zdania regułami, podgląd przed zapisem, widok zadań sklepu, zadania powtarzalne.
- **Poza zakresem:** dyktowanie, AI.
- **Obszar:** `backend/apps/store/`, `frontend/src/features/store/quick/`.
- **Zależy od:** 1.20 (Szybki zapis i zadania).
- **Człowiek:** nie; Krystian może dopisać zdania do zestawu.
- **Dokument:** `24` §2. Plansze: `SS-Zadania`, `T-SS-Notatka`.
- **KA:**
  1. Co najmniej 54 z 60 zdań rozpoznane w całości; w pozostałych człowiek poprawia jedno pole.
  2. Zdanie z plansz („zadzwonić do pani Haliny jutro o 10, 600 100 200”) daje rodzaj, termin, osobę i numer.
  3. „Jutro” przed dniem wolnym proponuje następny dzień pracy i mówi o tym.
  4. Nic nie zapisuje się bez potwierdzenia; zapis bez zasięgu działa jak w Szybkim zapisie.
  5. Zadanie z paska jest zwykłym zadaniem systemu i widać je na „Dziś”.

### 5S.2 Dzień sklepu
- **Status:** do zrobienia
- **Zakres:** jedna najważniejsza sprawa, oś dnia, zadania na godzinę i na wolną chwilę, odbiory, wiadomość z wczoraj, lista otwarcia.
- **Obszar:** `backend/apps/store/`, `frontend/src/features/store/day/`.
- **Zależy od:** 5S.1.
- **Dokument:** `24` §1, §3. Plansze: `Sklep`, `Noc-Sklep`, `T-SS-Start`.
- **KA:** kolejność spraw wynika z reguły z testem i jest wyjaśniona jednym zdaniem; kafelek bez źródła danych się nie pokazuje; ekran mówi, kiedy ostatnio odczytał dane.

### 5S.3 Przy ladzie
- **Status:** do zrobienia
- **Cel:** odpowiedź dla klienta w pięć sekund.
- **Zakres:** szukanie po nazwie i kodzie, cena, stan w punktach, miejsce, cena minimalna, „gdy nie ma”, „co dołożyć”, tryb klienta.
- **Obszar:** `backend/apps/store/`, `frontend/src/features/store/counter/`.
- **Zależy od:** 5S.2, próba 0.8 (odczyt stanów).
- **Człowiek:** T1, T2, T5.
- **Dokument:** `24` §1, §4. Plansze: `SS-Lada`, `Noc-SS-Lada`, `T-SS-Lada`.
- **KA:** wynik do 300 ms; w trybie klienta w drzewie strony nie ma zakupu, zysku, ceny minimalnej ani hurtowni; wyjście z trybu klienta wymaga gestu pracownika; stan pokazuje godzinę odczytu; skan nieznanego kodu proponuje notatkę „zapytaj”.

### 5S.4 Towar na stanie
- **Status:** do zrobienia
- **Obszar:** `backend/apps/store/`, `frontend/src/features/store/stock/` · **Zależy od:** 5S.3 · **Dokument:** `24` §4 · **Plansza:** `SS-Towar`
- **KA:** „na ile dni” według reguły i wektorów, „za mało danych” zamiast liczby przy małej sprzedaży; dni bez towaru nie zaniżają średniej; lista 5000 pozycji z filtrem do 300 ms.

### 5S.5 Zatowarowanie
- **Status:** do zrobienia
- **Obszar:** `backend/apps/store/`, `frontend/src/features/store/replenish/` · **Zależy od:** 5S.4, hurtownie z fali 1B · **Człowiek:** T6, T7 · **Dokument:** `24` §4 · **Plansze:** `SS-Braki`, `T-SS-Braki`
- **KA:** każda pozycja ma powód; listę zatwierdza osoba z prawem, system niczego nie wysyła; pytania klientów bez wyniku są źródłem; pozycja z „Co zalega” nie pojawia się w propozycji; telefony prowadzą do aplikacji ofert.

### 5S.6 Ceny i cenówki
- **Status:** do zrobienia
- **Obszar:** `backend/apps/store/`, `frontend/src/features/store/price-tags/` · **Zależy od:** 5S.3 · **Człowiek:** T4 · **Dokument:** `24` §1 · **Plansze:** `SS-Cenowki`, `T-SS-Cenowka`
- **KA:** obniżka bez najniższej ceny z 30 dni nie drukuje się; etykieta nie zawiera zakupu ani kodu zdradzającego zakup; arkusz A4 w trzech rozmiarach zgadza się co do milimetra w PDF; lista „cena na półce inna niż w kasie” po zmianach z nocy; cena jednostkowa tam, gdzie jest wymagana.

### 5S.7 Przyjęcie dostawy
- **Status:** do zrobienia
- **Obszar:** `backend/apps/store/`, `frontend/src/features/store/delivery/` · **Zależy od:** 5S.5 · **Dokument:** `24` §3 · **Plansze:** `SS-Dostawa`, `T-SS-Dostawa`
- **KA:** różnice (brak, nadmiar, inny towar) mają powód i gotową wiadomość do hurtowni; „ktoś czeka na ten towar” tworzy zadanie, a nie SMS; przerwane skanowanie wraca w tym samym miejscu; stan w Subiekcie zmienia człowiek.

### 5S.8 Kasa i koniec dnia
- **Status:** do zrobienia
- **Obszar:** `backend/apps/store/`, `frontend/src/features/store/closing/` · **Zależy od:** 5S.2; porównanie z raportem po próbie 0.8 · **Dokument:** `24` §4 · **Plansza:** `SS-Zmiana`
- **KA:** liczenie nominałami daje sumę z serwera; różnica powyżej progu wymaga powodu; zamknięcia nie da się poprawić, tylko uzupełnić; wiadomość na jutro jest pierwszą rzeczą rano.

### 5S.9 Co zalega i Wyniki
- **Status:** do zrobienia
- **Obszar:** `backend/apps/store/`, `frontend/src/features/store/results/` · **Zależy od:** 5S.4 i co najmniej 60 dni historii · **Dokument:** `24` §1, §4 · **Plansze:** `SS-Zalega`, `SS-Wyniki`
- **KA:** zysk po przecenie liczy serwer przy ruchu suwaka; raport nie ma podziału na osoby w żadnym widoku ani eksporcie; każdy wniosek ma liczbę, z której wynika; „kupują razem” od 10 wspólnych paragonów.

### 5S.10 Liczenie towaru i plan sklepu
- **Status:** do zrobienia
- **Obszar:** `backend/apps/store/`, `frontend/src/features/store/{count,plan}/` · **Zależy od:** 5S.4 · **Człowiek:** T3 · **Dokument:** `24` §3 · **Plansze:** `SS-Liczenie`, `SS-Plan`
- **KA:** dziesięć pozycji dziennie dobranych według wartości i różnic; różnica wymaga powodu i trafia na listę poprawek w Subiekcie; plan działa z klawiatury i ma listę półek obok; produkt bez miejsca jest widoczny.

### 5S.11 Odbiór fali 5S
- **Status:** do zrobienia
- **Człowiek:** tak: `/odbior 5S`; sprzedawca pracuje na systemie tydzień i zapisuje, co przeszkadzało.
- **KA:** pięć zadań bez pomocy, w tym notatka jednym zdaniem w 10 sekund; uwagi rozdzielone na błędy, zmiany i pomysły.

---

## Dalsze fale: epiki

Kroki rozpisujemy po odbiorze poprzedniej fali. Kolumna „Przed rozpisaniem” mówi, co musi być wiadome.

| Fala | Epiki | Przed rozpisaniem |
|---|---|---|
| 1B | Oferta z arkusza; Hurtownie i opiekunowie z szukaniem w plikach; proforma z kodem QR i potwierdzenie zamówienia; Projekty z akceptacją; układanie pulpitu i menu, pełna personalizacja wyglądu; pierwszy dzień pracownika; ekran Ustawień i dziennik zdarzeń; pełny eksport danych | raport 0.13, uwagi z 1A |
| Obok | Czas pracy: rejestracja, urlopy, zestawienie; potem premie | zasady potwierdzone przez księgową; sprawdzian: klocek nie wymaga zmian w ofertach |
| 2 | Poczta; Połączenia; Należności i limit kupiecki; Kalendarz; Firma teraz; Pulpit właściciela z prognozą pieniędzy; Sprzedaż i wyniki; Moje miejsce (prywatne notatki); odpowiedzi z liczbami w pasku; akceptacja oferty z linku; silnik reguł; ceny zakupu z KSeF; przycisk do panelu napraw z jednym logowaniem; naprawy na karcie klienta; Tablica firmy i Przydatne; **formularze stron wysyłają zapytania do systemu, źródło zapytania przy sprawie** | raporty 0.11 i 0.12, mniejszy test bezpieczeństwa, decyzja o AI i umowie powierzenia |
| 3 | Zlecenia; Zakupy; dokumenty zlecane Subiektowi; Kasy i odnowienia; Umowy; Opieka IT; Rozmowy; urządzenia z kodem QR; stanowisko Montaże (plan obiektu, zdjęcia, materiały w aucie); stanowisko Warsztat: tablica Rabki i Zakopanego, karta naprawy, czynności przez panel napraw (ADR 0017); wiadomości z napraw z szablonami; konta klientów z zaproszeniem; pilotaż Strefy Biznes; **zgłoszenie z kodu QR i jedna lista usług na stronach** | raporty 0.9 i 0.10, lista firm do pilotażu |
| 4 | Telefony i TV; automatyczny odczyt zamówień z Allegro (ręczny wpis i zysk są w fali 1E); Przetargi; Gwarancje; Faktury kosztowe; Koniec miesiąca dla księgowości; samodzielna rejestracja firm; Strefa Biznes dla wszystkich; Centrum Strefy; **wejście do Stref i podstrona o Strefach na każdej stronie firmy, wynik obietnic na stronach** | pełny test bezpieczeństwa, regulamin |
| 5 | Sklep i serwis: odbiory, promocje i kody (dzień sklepu jest w fali 5S); Strefa Klienta | codzienna obsługa w obu sklepach |
| Od 2 | Asystent AI; Baza wiedzy; Zasoby: auta z przeglądem, ubezpieczeniem, olejem, oponami, historią i kosztami, narzędzia i sprzęt powierzony z potwierdzeniem odbioru; Opinie | zestawy testowe, limit kosztów |
| Osobno | Marketing i promocja (moduł); materiały i kampanie | `90-pomysly-pozniej.md` |

Zmiany na stronach firmy powstają w repozytorium stron, nie tutaj. W tym repozytorium powstaje strona przyjmująca: punkt API dla formularzy, strona zgłoszenia z kodu QR, publiczne dane do „wyniku obietnic”.
