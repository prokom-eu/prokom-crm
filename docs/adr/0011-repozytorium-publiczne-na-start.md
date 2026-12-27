# ADR 0011: Repozytorium na początku publiczne

**Status:** obowiązuje do przełączenia na prywatne · **Data:** 2026-12-27 · **Decyzja:** Krystian Potaczek

## Kontekst

W publicznym repozytorium GitHub Actions i reguły gałęzi są bezpłatne. W prywatnym kosztują albo wymagają wyższego planu (`docs/13-ci-cd-i-pr.md` §6). Najwięcej biegów CI przypada na budowę fundamentu.

## Decyzja

Repozytorium startuje jako publiczne i przechodzi na prywatne przed próbą 0.8 (kopia bazy Subiekta), najpóźniej przed pierwszymi prawdziwymi danymi.

1. Dokumenty wewnętrzne i projekty ekranów leżą w `prywatne/`, wyłączonym z Gita.
2. W kodzie i ustawieniach startowych nie ma prawdziwych progów, stawek, narzutów ani nazw klientów.
3. Komentować i otwierać PR mogą tylko współpracownicy.
4. Nie ma pliku licencji, więc nikt nie dostaje zgody na użycie kodu.

## Konsekwencje

- To, co raz trafi do publicznego repozytorium, uznajemy za ujawnione na stałe. Ukrycie nie cofa cudzych kopii.
- Komentarz obcej osoby mógłby próbować sterować sesją Claude Code. Dlatego punkt 3 i zakaz w `CLAUDE.md`.

## Alternatywy odrzucone

- Prywatne od pierwszego commita: bezpieczniejsze, ale z kosztem Actions od pierwszego dnia.
- Publiczne na stałe: reguły cen, integracje i opis zabezpieczeń nie mogą zostać jawne przy pracy na prawdziwych danych.

## Jak sprawdzimy, że decyzja była dobra

Przełączenie nastąpiło przed 0.8, a przegląd historii nie znalazł danych firmy.
