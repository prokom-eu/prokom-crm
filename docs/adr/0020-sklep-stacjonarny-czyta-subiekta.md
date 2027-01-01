# ADR 0020: Sklep stacjonarny czyta Subiekta, a dokumenty wystawia człowiek

**Status:** propozycja · **Data:** 2027-01-01 · **Decyzja:** Krystian Potaczek

## Kontekst

Stany, paragony i przyjęcia są w Subiekcie GT. Dział „Sklep stacjonarny” ma podpowiadać, co zamówić, przecenić i policzyć.

## Decyzja

System czyta dane przez program w firmie i pokazuje godzinę odczytu. Przyjęcie towaru, poprawkę stanu, paragon i zmianę ceny w kasie wykonuje człowiek w Subiekcie. Zapis przez Sferę rozważamy osobno, po próbie 0.9 i po odbiorze fali 5S.

Dział porównuje towar i punkty. Nie mierzy pracowników: w modelu sprzedaży dziennej nie ma pola z osobą.

## Konsekwencje

- Nie ma ryzyka, że system popsuje stan magazynu albo dokument księgowy.
- Część czynności wymaga przepisania lub kliknięcia w dwóch programach.
- Liczby są tak świeże, jak ostatni odczyt.

## Alternatywy odrzucone

- Własny magazyn w CRM: dwa źródła prawdy o stanie.
- Zapis od pierwszego dnia: najdroższe błędy w najmniej sprawdzonym miejscu.

## Jak sprawdzimy, że decyzja była dobra

Po miesiącu pracy różnice między liczeniem a stanem nie rosną, a sprzedawca nie prowadzi własnej listy na kartce.
