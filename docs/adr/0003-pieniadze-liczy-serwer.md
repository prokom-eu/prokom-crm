# ADR 0003: Pieniądze liczy tylko serwer

**Status:** obowiązuje · **Data:** 2026-12-27 · **Decyzja:** Krystian Potaczek

## Kontekst

W aplikacji ofert telefonów logika cen istniała dwa razy: w backendzie i lustrzanie we frontendzie, ze wspólnymi wektorami testowymi. Każda zmiana reguły wymagała trzech zmian. W CRM reguł jest więcej: dwa sposoby liczenia VAT, rabaty, progi zgody, zysk i marża.

## Decyzja

Sumy, VAT, zysk, marżę, narzut i progi liczy wyłącznie backend (`core/domain/money.py`, `apps/offers/domain/pricing.py`). Frontend pokazuje wynik z API. Podgląd w edytorze oferty to odpowiedź serwera na próbne przeliczenie. Przypadki są w `shared/test-vectors/`. Zmiana istniejącego zachowania tych plików wymaga decyzji Krystiana.

## Konsekwencje

- Jedna implementacja, jedna prawda, mniej testów.
- Edytor oferty woła serwer przy każdej zmianie pozycji: punkt przeliczenia musi odpowiadać szybko i nie zapisywać niczego.
- Bez sieci nie ma podglądu sum; edytor oferty wymaga połączenia.

## Alternatywy odrzucone

- Lustrzana logika we frontendzie: szybsza reakcja ekranu, ale podwójne utrzymanie i ryzyko rozjazdu o grosz.
- Wspólny kod skompilowany dla obu stron: nowa technologia do utrzymania przez jedną osobę.

## Jak sprawdzimy, że decyzja była dobra

Reguła lint nie znajduje działań na kwotach we frontendzie. Podgląd sum odpowiada poniżej 200 ms na danych ćwiczebnych.
