# ADR 0013: Spokojny wygląd z osobistymi ustawieniami zamiast kreski ze szczytami

**Status:** obowiązuje · **Data:** 2026-12-28 · **Decyzja:** Krystian Potaczek

## Kontekst

Pierwszy język wizualny opierał ekran Dziś na kresce ze szczytami. Był rozpoznawalny, ale wiązał system z jednym motywem, wymagał nauki i nie pasował do klientów spoza regionu. Zespół ma pracować na tym ekranie cały dzień, a obie Strefy mają wyglądać jak jeden produkt.

## Decyzja

Wygląd opisany w `17-wyglad.md`: jedna kolorowa karta na ekran, jasne karty, szkło tylko w nawigacji, krój Geist. Osobiste ustawienia są przy koncie na serwerze. Krok 0.6 obejmuje tryb, gotowe zestawy, wielkość tekstu i szerokość menu. Reszta personalizacji wchodzi w fali 1B razem z układaniem pulpitu.

## Konsekwencje

- Komponent `gran` nie powstaje, a ekran Dziś układa kolejkę według tej samej pilności.
- Trzy marki i dwa tryby to sześć zestawów tokenów: kontrast sprawdza test, a nie oko.
- Dowolny kolor wymaga funkcji poprawiającej kontrast, dlatego jest w 1B.

## Alternatywy odrzucone

- Pełna personalizacja od razu w 0.6: opóźnia pierwszy ekran z prawdziwymi danymi.
- Gotowy szablon ze sklepu: licencja nie pozwala na publiczne repozytorium, a układ nie pasuje do pracy firmy.
- Ustawienia w `localStorage`: nie idą za osobą i strona mruga przy wejściu.

## Jak sprawdzimy, że decyzja była dobra

Test z Pawłem i Kubą na pięciu zadaniach. Po miesiącu fali 1A: ile osób zmieniło zestaw i czy ktoś zgłosił, że czegoś nie widać.
