# ADR 0002: Czynność: uprawnienie, idempotencja i zdarzenie w jednej transakcji

**Status:** obowiązuje · **Data:** 2026-12-27 · **Decyzja:** Krystian Potaczek

## Kontekst

Z tych samych funkcji systemu ma korzystać ekran, zadanie w tle i później AI. Historia klienta, przypomnienia i raporty mają powstawać z jednego zapisu. Podwójne kliknięcie nie może zrobić dwóch ofert ani dwóch faktur.

## Decyzja

Każda zmiana danych to jedna funkcja w `application/commands.py`, zarejestrowana dekoratorem `@command`. Dekorator sprawdza prawo, otwiera transakcję, obsługuje klucz idempotencji i wymaga, żeby czynność zapisała zadeklarowane zdarzenie. Zdarzenia są w jednej tabeli, do której można tylko dopisywać. Odbiorcy dostają zdarzenia co najmniej raz: razem ze zdarzeniem powstaje wiersz doręczenia dla każdego z nich (`03-architektura.md` §5).

## Konsekwencje

- Nie da się zmienić danych bez śladu i bez sprawdzenia prawa.
- Rejestr czynności jest listą tego, co system potrafi: używa go bramka AI i testy fundamentu.
- Każdy odbiorca zdarzeń musi być odporny na powtórzenie.
- Dochodzi trochę ceremonii przy prostych zmianach; proste słowniki i ustawienia mogą zostać zwykłym Django.

## Alternatywy odrzucone

- Sygnały Django i logika w `save()`: niewidoczne zależności, trudne testy.
- Osobny broker zdarzeń: za duży dla jednej firmy.
- Dziennik zmian jako dodatek na końcu: tego, czego nie zapisano od pierwszego dnia, nie da się odtworzyć.

## Jak sprawdzimy, że decyzja była dobra

Testy fundamentu 1, 3 i 7 przechodzą po całym rejestrze. Oś czasu klienta powstaje bez osobnego kodu w klockach.
