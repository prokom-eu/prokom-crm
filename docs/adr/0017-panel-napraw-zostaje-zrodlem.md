# ADR 0017: Panel napraw zostaje źródłem napraw, CRM pracuje przez jego API

**Status:** propozycja, czeka na zgodę Krystiana na zmiany w panelu · **Data:** 2026-12-28

## Kontekst

Serwisanci mają działający panel w prokomserwis.pl: naprawy, wyceny, części, protokoły, szablony wiadomości, a także własny czas pracy, zadania, kalendarz i klientów. CRM ma pokazać im cały dzień w jednym miejscu. Przepisanie panelu do CRM kosztowałoby miesiące, a dwa osobne systemy napraw dałyby dwie prawdy.

## Decyzja

1. Naprawa, wycena naprawy, części i protokoły istnieją tylko w panelu napraw. CRM przechowuje odnośnik (`ExternalRef`) i ostatni znany stan z godziną.
2. Czas pracy, zadania, kalendarz, urlopy i karta klienta są w CRM. Tych samych funkcji w panelu przestajemy używać, gdy klocek w CRM jest odebrany.
3. Najczęstsze czynności (zmiana etapu, zdjęcie, notatka, wydanie, odpowiedź klientowi) CRM wykonuje przez API panelu, w imieniu konkretnej osoby.
4. Pocztę o naprawach czyta jeden system. Do odbioru klocka Poczta jest nim panel, potem CRM.
5. Wdrożenie w trzech etapach: przycisk z jednym logowaniem, podgląd, praca z CRM.

## Odrzucone

- **Przepisanie panelu do CRM.** Duży koszt i ryzyko dla codziennej pracy, bez zysku dla klienta.
- **Osadzenie panelu w ramce.** Dwa menu, dwa logowania, zły efekt w telefonie i osłabienie ochrony przed osadzaniem.
- **Wspólna baza.** Łamie granice klocków, a zmiana w jednym psuje drugi.

## Skutki

- Panel wymaga małych zmian: punkt przyjęcia jako pole, jednorazowe logowanie z CRM, konto techniczne, zdarzenia wychodzące (`08-integracje.md` §6). Dziś jego backend jest zamrożony, więc każda zmiana czeka na zgodę.
- Gdy panel nie odpowiada, CRM pokazuje ostatni stan z godziną, a czynności czekają w kolejce. Panel działa sam.
