# Praca równoległa

Skill `/fala` sam uruchamia do trzech budowniczych w osobnych worktree. Ten plik jest na wypadek, gdy chcesz to zrobić ręcznie.

## Dwie albo trzy sesje w osobnych oknach

Każda w swoim worktree, na krokach o rozłącznych „Obszarach”:

```
claude --worktree krok-1-12 --permission-mode auto --settings infra/claude/tryb-auto.json
```

a w środku:

```
/krok 1.12
```

W nowym worktree pierwsza komenda to `make setup`. Testy mają własną bazę wyliczoną z nazwy worktree, więc sesje sobie nie przeszkadzają.

## Zasady

- Kroki rdzenia (0.2–0.5), pliki wspólne (`backend/config/`, `backend/core/`, zależności, `Makefile`, CI) robi jedna sesja prowadząca, po kolei.
- Dwa kroki tego samego klocka nie idą równolegle.
- Każda sesja scala własne PR przez `/pr`. Konflikt rozwiązuje ta sesja, która scala druga.
- Co trzy scalone PR ktoś sprawdza main (`gh run list --branch main --limit 3`).
- Więcej niż trzy sesje naraz nie przyspieszają pracy: rośnie liczba konfliktów i koszt.

## Które kroki nadają się do pracy równoległej

| Kiedy | Tory |
|---|---|
| po 0.1 | rdzeń 0.2→0.5 (prowadzący) · wygląd 0.6 część A · program w firmie 0.7 po 0.4 |
| start 1A | klienci 1.1 · katalog 1.12 · pieniądze ofert 1.13 |
| po 1.1 | import 1.2 · karta 1.3 · sprawy 1.4 |
| po 1.4 | zadania 1.5 · przekrój AI 1.11 |
| po 1.5 | ekran spraw 1.6 · szybki zapis 1.7 |
| po 1.14 | zatwierdzanie i praca we dwóch 1.15 · PDF 1.16 |
