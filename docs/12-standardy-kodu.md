# 12. Standardy kodu

Kod ma być czytelny dla jednej osoby, która wróci do niego za rok. Reguły szczegółowe dla plików są w `.claude/rules/` i ładują się same przy pracy nad pasującymi ścieżkami. Ten dokument mówi, dlaczego i jak je stosować.

## 1. Zasady i co ich pilnuje

| Zasada | Jak ją stosujemy | Co jej pilnuje |
|---|---|---|
| TDD (Beck) | najpierw test reguły, potem kod, potem porządki | progi pokrycia domeny w CI |
| Clean Code i SOLID (Martin) | nazwy z języka firmy, małe funkcje, jedna odpowiedzialność | linter, limit złożoności, przegląd |
| Clean Architecture (Martin) | czysta domena, porty i adaptery | import-linter i testy architektury |
| Język domeny (Evans) | „sprawa”, „oferta”, „opiekun” znaczą to samo w rozmowie i w kodzie | `02-slownik.md` |
| Refaktoryzacja (Fowler) | małe kroki, osobny commit | testy zielone po każdym kroku |
| DRY i pocisk smugowy (Hunt, Thomas) | jedna reguła w jednym miejscu; najpierw cienka działająca całość | kolejność kroków w planie |
| Zawodowstwo (Mancuso) | zostaw kod lepszym, mów o ryzyku, nie skracaj testów pod termin | definicja „gotowe” |

## 2. Nazwy i język

- Kod, identyfikatory, nazwy tabel, komunikaty logów: po angielsku, według `02-slownik.md`.
- Interfejs, komunikaty dla użytkownika, dokumentacja, commity, opisy PR, komentarze `why:`: po polsku.
- Adresy ekranów są częścią interfejsu, więc po polsku: `/klienci`, `/sprawy`, `/oferty`, `/dzis`.
- Nazwa mówi, co rzecz znaczy dla firmy, nie jak jest zbudowana: `send_offer`, nie `process_offer_data`.
- Bez skrótów poza powszechnymi (`id`, `vat`, `nip`, `ean`, `pdf`, `dto`).

## 3. Python

- Typy wszędzie, `mypy` w trybie strict.
- Funkcja do 20 linii, twardy limit 40. Do 3 argumentów pozycyjnych, reszta nazwana. Bez argumentów-flag.
- Obiekty wartości: `@dataclass(frozen=True, slots=True)` z walidacją w `__post_init__`. Enumy zamiast napisów.
- Wyjątki domenowe dziedziczą po `DomainError`, niosą dane i mają kod dla API. Nie łapiemy `Exception` bez ponownego zgłoszenia.
- Bez logiki w widokach, serializerach, `Model.save()`, sygnałach i zadaniach Celery.
- Zapytania do bazy tylko w `application/queries.py` i w repozytoriach klocka. Listy zawsze z `select_related` albo `prefetch_related` i z testem liczby zapytań.
- Komentarz tłumaczy „dlaczego”, nigdy „co”. Odstępstwo od reguły ma komentarz `why:`.
- Formatowanie i lint: ruff. Nie dyskutujemy ze stylem, tylko go stosujemy.

## 4. TypeScript

- `strict`, `noUncheckedIndexedAccess`, zakaz `any`.
- Komponent robi jedną rzecz i ma do 150 linii. Logika w hookach i w `lib/`, nie w JSX.
- Dane z API tylko przez wygenerowanego klienta i TanStack Query.
- Frontend nie liczy pieniędzy i nie decyduje o uprawnieniach. Ukrycie przycisku to wygoda, nie zabezpieczenie.
- Teksty interfejsu w jednym pliku na funkcję (`texts.ts`), prostym językiem.
- Dostępność jest częścią definicji „gotowe” (`17-gran-ui.md` §6).

## 5. Baza i migracje

Reguły: `.claude/rules/migrations.md`. Najważniejsze: małe migracje, liniowe w klocku, wstecznie zgodne, nigdy edycja migracji, która jest na main.

## 6. Commity i PR

- Conventional Commits po polsku: `feat(offers): dodaj wersje oferty`, `fix(cases): licz termin w godzinach pracy`, `refactor(core): wydziel rejestr czynności`, `test`, `docs`, `chore`, `ci`, `build`, `perf`, `revert`.
- Zakres w nawiasie to nazwa klocka albo `core`, `frontend`, `agent`, `ci`, `docs`.
- Refaktoryzacja w osobnym commicie. Zmiana zachowania i porządki nie mieszają się.
- Jeden PR to jedna rzecz, najchętniej do 400 linii własnego kodu (bez plików generowanych i blokad). Krok planu może mieć kilka PR pod rząd.
- Tytuł PR w formacie commita: squash użyje go jako komunikatu.
- Opis PR według szablonu: co i dlaczego, mapa KA → testy, dowód, ryzyko i jak cofnąć.

## 7. Definicja „gotowe”

Krok jest gotowy, gdy:

1. każde kryterium akceptacji ma test, który przechodzi,
2. `make check` przechodzi lokalnie i w CI,
3. czynności mają testy fundamentu: odmowa bez prawa, zdarzenie, idempotencja,
4. wyjścia dla klienta mają test zakazanych pól,
5. ekran ma zrzuty 1440 i 390 px porównane z `prywatne/ekrany/`, stany: pusty, ładowanie, błąd, brak sieci,
6. dokumentacja i słownik są zaktualizowane w tym samym PR,
7. przegląd subagenta `code-reviewer` nie ma uwag krytycznych,
8. PR jest scalony, a main zielony,
9. status kroku w `14-plan-realizacji.md` to „zakończony” z numerem PR.

## 8. Czego nie robimy

- Nie wyłączamy testów i nie obniżamy progów.
- Nie dodajemy `# noqa`, `# type: ignore`, `eslint-disable`, `any` bez komentarza `why:`.
- Nie zostawiamy martwego kodu, zakomentowanych fragmentów ani `TODO` bez numeru zgłoszenia.
- Nie budujemy na zapas: żadnych pustych tabel, wyszarzonych przycisków ani abstrakcji „na przyszłość”.
- Nie dodajemy zależności bez uzasadnienia w PR.

## 9. Checklista przeglądu

Używa jej subagent `code-reviewer` i Krystian przy odbiorze.

**Wymagania**
- [ ] Każde KA kroku ma test. Zakres nie wychodzi poza krok i jego „Obszar”.

**Architektura**
- [ ] Reguły w `domain`, przypadki użycia w `application`, cienkie wejścia.
- [ ] Brak importów frameworków w domenie i cudzych modeli między klockami. Rdzeń nie zna klocków.
- [ ] Świat zewnętrzny przez port z atrapą.

**Fundament**
- [ ] Czynność sprawdza prawo do czynności i do rekordu.
- [ ] Czynność zapisuje zdarzenie w tej samej transakcji.
- [ ] Tworzenie i wysyłanie jest odporne na powtórzenie.
- [ ] Nowe pola mają klasę danych.

**Domena**
- [ ] Pieniądze przez `Money`, bez `float`; nazwane netto i brutto, narzut i marża.
- [ ] Terminy przez `BusinessCalendar`, czas przez `Clock`.
- [ ] Wysłana wersja oferty nie daje się zmienić. Pozycja ma kopię danych produktu.

**Wyjścia dla klienta**
- [ ] Osobny serializer z jawną listą pól, test zakazanych pól, test izolacji klientów.

**Testy**
- [ ] Zachowanie, nie implementacja. Bez atrap własnego kodu. Deterministyczne. Szybkie.
- [ ] Przypadki brzegowe pieniędzy i dat w `shared/test-vectors/`.

**Czytelność**
- [ ] Nazwy ze słownika. Małe funkcje. Brak komentarzy „co”. Brak martwego kodu.

**Operacyjność**
- [ ] Brak zapytań N+1. Logi bez danych osobowych. Migracja mała i wstecznie zgodna.
