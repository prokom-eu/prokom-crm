# ADR 0009: Identyfikatory UUID i czytelne numery nadawane przez bazę

**Status:** obowiązuje · **Data:** 2026-12-27 · **Decyzja:** Krystian Potaczek

## Kontekst

Rekordy muszą mieć stały identyfikator: do linków, zdarzeń, scalania kart i przyszłego AI. Ludzie potrzebują krótkich numerów ofert i spraw. W dotychczasowych ofertach zdarzył się ten sam numer u dwóch klientów.

## Decyzja

Klucz główny to UUID w wersji 7 (sortowalny po czasie utworzenia). Python 3.14 ma go w bibliotece standardowej (`uuid.uuid7()`), więc osobnej biblioteki nie potrzebujemy. Numer sprawy i oferty nadaje baza przy zapisie, z osobnego licznika. Publiczne linki używają losowych tokenów z terminem, nie identyfikatorów.

## Konsekwencje

- Identyfikator nie zdradza liczby rekordów i nie koliduje przy imporcie.
- Uprawnienia sprawdzamy zawsze: identyfikator nie jest tajemnicą. Zdradza też czas utworzenia rekordu, więc nigdy nie zastępuje tokenu.
- Numer dla ludzi ma własny wzór w ustawieniach.

## Alternatywy odrzucone

- Kolejne liczby jako klucz: łatwe do zgadnięcia, kolizje przy scalaniu danych.
- UUID w wersji 4: gorsza lokalność indeksów.
- Numer oferty jako klucz: zmiana wzoru numeru zmieniałaby klucze.

## Jak sprawdzimy, że decyzja była dobra

Test współbieżności: dwa zapisy jednocześnie dają różne numery. Scalenie kart nie psuje żadnego linku.
