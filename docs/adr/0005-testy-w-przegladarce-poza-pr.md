# ADR 0005: Testy w przeglądarce poza PR, budżet czasu sprawdzeń

**Status:** obowiązuje · **Data:** 2026-12-27 · **Decyzja:** Krystian Potaczek

## Kontekst

W repozytorium stron pełne testy w przeglądarce biegły w każdym PR. Mediana sprawdzenia wynosiła 13,4 minuty, 10% biegów trwało ponad 33 minuty, a 44% biegów nie kończyło się na zielono. W aplikacji ofert, bez takich testów w PR, mediana wynosiła 1,1 minuty. Szczegóły: `prywatne/analiza-warsztatu-2026-12-27.md`.

## Decyzja

PR sprawdza tylko to, co szybkie i deterministyczne: lint, typy, granice, migracje, testy domeny, przypadków użycia, API i komponentów, kontrakt, build, sekrety. Testy `slow` i testy w przeglądarce biegną po scaleniu do main i na żądanie. Cel: mediana PR do 5 minut, 90% biegów do 8 minut. Test bez znacznika `slow` ma twardy limit 5 sekund. Ścieżek w przeglądarce jest kilka i mają zamkniętą listę.

## Konsekwencje

- PR jest sprawdzony w minuty, więc automat może go scalić od razu.
- Błąd widoczny tylko w przeglądarce wyjdzie po scaleniu: dlatego czerwony main ma pierwszeństwo, a cofnięcie PR jest dozwolone bez pytania.
- Reguły muszą mieć testy na niższych poziomach; test w przeglądarce nie zastępuje testu domeny.

## Alternatywy odrzucone

- Pełne testy w przeglądarce w PR: pewniejsze, ale to one dały kwadrans czekania i większość czerwonych biegów.
- Wybór testów w przeglądarce po ścieżkach zmian: działało częściowo w repozytorium stron, było trudne w utrzymaniu.

## Jak sprawdzimy, że decyzja była dobra

`make ci-czasy`: mediana PR poniżej 5 minut i co najmniej 85% PR zielonych za pierwszym razem. Czerwony main rzadziej niż raz w tygodniu.
