---
name: spike
description: "Przeprowadza próbę techniczną (krok typu „próba” z docs/14) i zapisuje raport z odpowiedzią tak albo nie w docs/spikes."
argument-hint: "[id-kroku, np. 0.5]"
disable-model-invocation: true
---

Przeprowadzasz próbę: **$ARGUMENTS**

Próba odpowiada na pytanie, zanim zbudujemy na nim moduł. Wynik to raport, nie kod produkcyjny.

1. Odczytaj z `docs/14-plan-realizacji.md` pytania próby i KA.
2. Kod próby umieść w `spikes/<id>-<nazwa>/`. Ma być prosty i czytelny, bez architektury. Nie przenoś go do `backend/` ani `frontend/`.
3. Próby z danymi firmy (Subiekt, SeKaFi, poczta, KSeF) działają **wyłącznie na kopii albo koncie testowym**, które przygotuje Krystian. Bez niej napisz instrukcję „czego potrzebuję i jak to przygotować” i zakończ. Nigdy nie łącz się z produkcyjną bazą, skrzynką ani bramką.
4. Danych z próby nie commituj. Do raportu trafiają tylko liczby, nazwy tabel i pól oraz zanonimizowane przykłady.
5. Wobec stron trzecich: mało zapytań, opóźnienia między nimi, bez obchodzenia zabezpieczeń. Do paneli hurtowni nie logujemy się w próbach bez pisemnej zgody hurtowni.
6. Raport `docs/spikes/<id>-<nazwa>.md`:
   - pytania → odpowiedzi z dowodami (wynik polecenia, czas, liczba rekordów),
   - werdykt: **tak**, **tak z ograniczeniem** albo **nie**,
   - co to zmienia w `docs/08-integracje.md`, w planie i w ADR,
   - ryzyka, których próba nie rozstrzygnęła.
7. Poprawki w dokumentacji zaproponuj w tym samym PR. Zmiana planu (kolejność, zakres kroku) to lista „stop”: PR z etykietą `czeka-na-krystiana`.
