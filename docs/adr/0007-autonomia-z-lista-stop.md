# ADR 0007: Autonomia Claude Code z listą „stop” egzekwowaną skryptem

**Status:** obowiązuje · **Data:** 2026-12-27 · **Decyzja:** Krystian Potaczek

## Kontekst

Przy budowie stron każdy PR scalał człowiek: 125 PR czekało ponad godzinę. Krystian zgodził się 27.12.2026, żeby Claude Code sam tworzył, naprawiał i scalał PR, a on sprawdzał wynik na końcu. Jednocześnie system będzie trzymał dane klientów, marże i czas pracy.

## Decyzja

Claude Code scala własne PR skryptem `scripts/pr-merge.mjs` po zielonych sprawdzeniach. Zmiany z listy „stop” (`infra/github/stop-paths.json`: narzędzia i zasady pracy, bezpieczeństwo, pieniądze, wyjścia dla klienta, bramka AI, płace, dane po uruchomieniu, plan) dostają etykietę `czeka-na-krystiana` i czekają na etykietę `zgoda-krystiana`. Hook blokuje scalanie z pominięciem skryptu. Pełne zasady: `docs/15-praca-autonomiczna.md`.

## Konsekwencje

- Praca nie staje na człowieku przy zmianach, które da się cofnąć jednym `git revert`.
- Krystian czyta mało PR, ale te najważniejsze.
- Lista patrzy na ścieżki, więc wymaga też osądu sesji; odbiór fali jest drugą linią.
- Tryb auto Claude Code domyślnie blokuje scalanie bez człowieka: zgoda jest zapisana w `infra/claude/tryb-auto.json`, wczytywanym przez Krystiana.

## Alternatywy odrzucone

- Wszystko scala człowiek: sprawdzone, wolne.
- Wszystko scala automat: szybkie, ale bez hamulca przy pieniądzach i danych.
- Agenci GitHuba pilnujący PR po stronie organizacji: płatne, niepotrzebne przy jednym repozytorium.

## Jak sprawdzimy, że decyzja była dobra

Mediana od otwarcia PR do scalenia poniżej 10 minut. Żadna zmiana z listy „stop” nie trafia na main bez etykiety zgody (sprawdzane przy odbiorze fali).
