# ADR 0008: Kod po angielsku, interfejs i dokumentacja po polsku

**Status:** obowiązuje · **Data:** 2026-12-27 · **Decyzja:** Krystian Potaczek

## Kontekst

Firma i zespół mówią po polsku. Biblioteki, narzędzia i modele AI najlepiej radzą sobie z angielskimi identyfikatorami. Mieszanie języków w nazwach daje bałagan.

## Decyzja

Kod, identyfikatory, nazwy tabel i komunikaty logów są po angielsku. Interfejs, adresy ekranów, komunikaty dla użytkownika, dokumentacja, commity, opisy PR i komentarze `why:` są po polsku. `docs/02-slownik.md` łączy oba języki i jest aktualizowany w tym samym PR co kod.

## Konsekwencje

- Jedno pojęcie ma jedną nazwę w kodzie.
- Słownik staje się obowiązkowym dokumentem.
- Nazwy własne firmy (Grań, Strefa) zostają po polsku.

## Alternatywy odrzucone

- Wszystko po polsku: znaki diakrytyczne w kodzie i niespójność z bibliotekami.
- Wszystko po angielsku: dokumentacja nieczytelna dla firmy.

## Jak sprawdzimy, że decyzja była dobra

Przegląd nie znajduje dwóch nazw tego samego pojęcia. Nowa osoba rozumie kod po przeczytaniu słownika.
