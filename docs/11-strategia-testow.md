# 11. Strategia testów

Dwa cele naraz: pewność, że system liczy i chroni dane poprawnie, oraz sprawdzenie PR w kilka minut. W poprzednim projekcie mediana sprawdzenia PR wynosiła 13,4 minuty, a 44% biegów nie kończyło się na zielono, głównie przez testy w przeglądarce (`prywatne/analiza-warsztatu-2026-12-27.md`). Tutaj szybkość testów jest wymaganiem, nie życzeniem.

## 1. Piramida

| Poziom | Co sprawdza | Jak | Ile |
|---|---|---|---|
| Domena | reguły: pieniądze, pilność, warunki etapów, zgody | czysty Python, bez bazy | najwięcej; milisekundy |
| Przypadki użycia | czynność od wejścia do zdarzenia, z atrapami portów | pytest z bazą | każda czynność |
| API | kontrakt, 401 i 403, kształt odpowiedzi, liczba zapytań | klient DRF | każdy endpoint |
| Komponenty | zachowanie ekranu: formularz, stany pusty, błąd, ładowanie | Vitest i Testing Library | każda funkcja ekranu |
| Architektura i fundament | granice klocków, dziesięć testów fundamentu | pytest | stałe |
| Przeglądarka (e2e) | kilka pełnych ścieżek | Playwright | mało; lista w §5 |

Zasada: błąd łapiemy na najniższym poziomie, na którym da się go złapać. Test w przeglądarce nie sprawdza reguł pieniędzy.

## 2. Co biegnie gdzie

| Zestaw | W pętli pracy | W PR | Po scaleniu do main | W nocy |
|---|---|---|---|---|
| `make check-fast`: lint i testy dotkniętych klocków | tak | | | |
| `make check`: lint, typy, granice, migracje, testy szybkie z pokryciem, kontrakt API, build, sekrety | przed PR | tak | tak | |
| testy ze znacznikiem `slow` | | | tak | |
| testy w przeglądarce (`make e2e`) | na żądanie | | tak | |
| podatności w zależnościach | | | | tak |

Testy w przeglądarce nie blokują PR (ADR 0005). Czerwony wynik po scaleniu zakłada zgłoszenie `main-czerwony`, a naprawa ma pierwszeństwo przed każdą inną pracą.

## 3. Budżet czasu

| Co | Cel | Twarda granica |
|---|---|---|
| `make check-fast` | do 20 s | 60 s |
| sprawdzenie PR w CI, mediana | do 5 min | 8 min dla 90% biegów |
| pojedynczy test bez znacznika `slow` | do 1 s | 5 s (limit czasu testu) |
| cały zestaw szybkich testów backendu | do 2 min | 3 min |
| testy w przeglądarce po scaleniu | do 6 min | 10 min |

- Limit 5 s dotyczy osobno testu i każdego przygotowania (fixture) robionego dla jednego testu. Przygotowanie wspólne, na przykład założenie bazy, się nie liczy, także gdy zamawia je dopiero pierwszy test.
- `pytest --durations=20` pokazuje najwolniejsze testy w każdym biegu.
- Test wolniejszy niż 1 s dostaje znacznik `slow` z komentarzem `why:` albo zostaje przyspieszony. Najczęstsze przyczyny: niepotrzebna baza, tworzenie zbyt wielu obiektów, prawdziwe generowanie PDF.
- Gdy mediana PR przekracza 5 minut (`make ci-czasy`), następny PR to przyspieszenie testów, a nie nowa funkcja.

## 4. Zasady pisania

- TDD: test najpierw, czerwony z właściwego powodu, minimalny kod, refaktor.
- Nazwa opisuje zachowanie. Jedno pojęcie na test. Układ: przygotowanie, działanie, sprawdzenie.
- Nie atrapujemy własnego kodu ani ORM. Porty mają atrapy:

| Port | Atrapa |
|---|---|
| `Clock` | `FixedClock` |
| `BreachedPasswords` (wycieki haseł) | `FakeBreachedPasswords` |
| `Mailer` | `InMemoryMailer` |
| `CompanyRegistry` (GUS) | `FakeGus` z zapisanymi odpowiedziami |
| `PdfRenderer` | `FakePdf` (zwraca tekst, który da się sprawdzić) |
| `FileStorage` | `MemoryStorage` |
| `AiModel` | `FakeAi` z odpowiedziami ze scenariusza |
| źródło programu w firmie | `FakeSubiekt` |

- Prawdziwy PDF sprawdza kilka testów `slow`. Reszta używa atrapy.
- Dane przez fabryki. Czas przez `time-machine`. Tylko zmyślone dane (`09-bezpieczenstwo-rodo.md` §3).
- Pieniądze i dni robocze: przypadek dopisujesz do `shared/test-vectors/*.jsonl`.
- Każda czynność ma trzy testy fundamentu: odmowa bez prawa, zapis zdarzenia, powtórzenie z tym samym kluczem.
- Każde wyjście dla klienta ma test zakazanych pól i test „klient A nie odczyta danych klienta B”.
- Każda lista w API ma limit liczby zapytań do bazy.

### Testy równoległe i wiele worktree

Kilka sesji Claude Code pracuje naraz w osobnych worktree, więc testy nie mogą sobie przeszkadzać:

- Baza testowa ma nazwę wyliczoną z nazwy katalogu worktree (ustawienia testowe). `pytest -n auto` dokłada własny przyrostek dla każdego procesu.
- Żadnych stałych portów. Serwery do testów w przeglądarce i do zrzutów startują na porcie wyliczonym z nazwy worktree.
- Żadnych plików zapisywanych w katalogu repozytorium. Pliki tymczasowe przez `tmp_path`.
- Jedna instancja Postgresa i Redisa w Dockerze obsługuje wszystkie worktree (`make services`). Redis w testach używa osobnego numeru bazy na worktree albo atrapy.

## 5. Ścieżki w przeglądarce

Tylko te. Nowa ścieżka wymaga uzasadnienia w PR i zastępuje test niższego poziomu tylko wtedy, gdy inaczej się nie da.

| Nr | Ścieżka | Od kroku |
|---|---|---|
| 0 | strona startowa panelu woła API przez przekazywanie `/api`, bez błędów w konsoli | 0.1 |
| 0a | strona komponentów `/podglad`: długie nazwy i kwoty mieszczą się w kartach przy 390, 1024 i 1600 px, ustawienia „mniej ruchu” i „mniej przezroczystości” działają; układ liczy dopiero przeglądarka | 0.6 |
| 1 | logowanie z drugim składnikiem, wejście na ekran Dziś, wylogowanie; pierwsze logowanie z kodami zapasowymi; klucz dostępu zamiast kodu; dwie osoby po kolei w jednej karcie | 0.6 |
| 1b | skrypt wpisany w nazwę jest tylko tekstem, obcy skrypt zatrzymuje CSP, w pamięci przeglądarki nie ma śladu sesji | 0.6 |
| 1c | test dostępności (axe) i cele dotyku od 44 px na każdym kroku logowania i na koncie, w obu trybach; kontrast i wymiary liczy dopiero przeglądarka | 0.6 |
| 1d | rama: menu mieści się przy 700, 900 i 1400 px, szerokość myszą i klawiaturą, pasek z klawiatury i jego szerokość, telefon 390 px, axe i 44 px w obu trybach; wymiary liczy dopiero przeglądarka | 0.6 |
| 1e | Strefa otwiera się bez logowania, nie pyta API, a nieznany adres nie prowadzi do logowania pracowników | 0.6 |
| 1a | wygląd: zmiana trybu i zestawu działa od razu, zostaje po odświeżeniu, a na drugim urządzeniu jest już w pierwszym kadrze (strona bez skryptów); kadr widać tylko w przeglądarce | 0.6 |
| 1f | Szybki zapis: trzy dotknięcia i zdjęcie, zapis bez sieci przetrwa zamknięcie karty i idzie raz, powrót sieci wysyła sam, następna osoba nie widzi cudzego; pamięci IndexedDB i braku sieci nie ma poza przeglądarką | 1.8 |
| 1g | szkic staje się sprawą z nowym klientem albo zadaniem, a pomyłkę odrzuca się z powodem; ścieżka 2 pomija nowego klienta i zadanie | 1.8 |
| 1h | manifest i ikony otwierają się z właściwym typem na logowaniu, a w Strefie ich nie ma; nagłówki daje dopiero działający serwer | 1.8 |
| 1i | oferta z linku: klient czyta ją bez logowania, adres strony nie wychodzi w `Referer`, strona nie woła API, a zły albo ucięty link nie prowadzi do logowania pracowników; nagłówki, CSP i układ daje dopiero przeglądarka | 1.16 |
| 2 | Szybki zapis bez zasięgu → szkic po odzyskaniu sieci → dokończenie jako sprawa → sprawa na ekranie Dziś | 1.10 |
| 3 | nowy klient po NIP (atrapa GUS) → ostrzeżenie o podwójnej karcie → scalenie. Danych z GUS jeszcze nie ma (`06` §4), więc na razie nazwę wpisuje człowiek; atrapa dojdzie razem z nimi | 1.10 |
| 4 | oferta: pozycje → wysłanie do szefa → próba wysyłki bez zatwierdzenia odrzucona → zatwierdzenie → zmiana ceny wraca do szefa → zatwierdzenie → PDF → oznaczenie „wysłana” → zadanie „zadzwoń” | 1.20 |
| 5 | Szybka oferta: produkt → cena → tryb klienta → wydruk; w trybie klienta nie ma danych poufnych w drzewie strony | 1.20 |
| 6 | osoba bez prawa `offers.view_cost` nie widzi zakupu ani zysku na żadnym ekranie oferty | 1.20 |

Zasady e2e: dane z `make seed`, a gdy test się loguje, świeże zmyślone konto (`e2e/support/person.ts`), bo kod z telefonu działa raz; każda ścieżka niezależna, bez czekania na czas (`waitForTimeout` zakazane), selektory po roli i nazwie. Test niestabilny naprawiamy od razu albo usuwamy z opisem; nigdy nie ponawiamy do skutku.

## 6. Pokrycie

| Zakres | Próg |
|---|---|
| cały backend | 85% linii |
| `apps/*/domain` i `core/domain` | 95% linii i gałęzi |
| `core/domain/money.py`, `apps/offers/domain/pricing.py` | 100% gałęzi |
| frontend: `src/features/*/lib` i `src/shared` | 90% linii |

Progi domeny i pieniędzy sprawdza `scripts/progi-pokrycia.mjs`, osobno dla linii i osobno dla gałęzi.

Pokrycie jest podłogą, nie celem. Progów nie obniżamy, żeby PR przeszedł.

## 7. Zrzuty ekranów

Po zmianie ekranu `make shots` robi zrzuty w szerokości 1440 i 390 px na danych ćwiczebnych. Autor porównuje je z `prywatne/ekrany/` i wypisuje różnice w PR. Zrzuty z PR nie są commitowane; trafiają do opisu PR albo do `docs/odbiory/` przy odbiorze fali. Automatycznego porównywania pikseli nie wprowadzamy na start: daje dużo fałszywych alarmów i spowalnia CI.

## 8. Jakość danych i AI

- Raz w miesiącu: jaki procent zamkniętych spraw ma klienta, wynik i powód. Cel 90%. Poniżej poprawiamy ekran, nie upominamy ludzi.
- Funkcja AI ma zestaw 20–50 zanonimizowanych przypadków z oczekiwanym wynikiem. Zmiana modelu, instrukcji albo wyszukiwania uruchamia zestaw; gorszy wynik zatrzymuje wdrożenie.
