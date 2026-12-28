# ADR 0016: Oferta z biura przechodzi przez właściciela, z wyjściem awaryjnym

**Status:** obowiązuje · **Data:** 2026-12-28 · **Decyzja:** właściciel firmy (oferty przez niego); wyjątki podał Krystian Potaczek, do potwierdzenia przez właściciela (K18)

## Kontekst

Plan zakładał zgodę właściciela tylko przy niskiej marży, wysokiej kwocie albo dużym rabacie. Właściciel chce widzieć i zatwierdzać oferty przed wysłaniem. Firma obiecuje jednak odpowiedź w określonym czasie, a właściciel bywa w trasie. Klient przy ladzie nie poczeka na decyzję z telefonu.

## Decyzja

1. Każda wersja pełnej oferty wymaga zatwierdzenia osoby z prawem `offers.approve`. Progów marży, kwoty i rabatu nie ma.
2. Szybka oferta przy ladzie wychodzi od razu. Właściciel widzi ją w tej samej chwili.
3. Wyceny napraw nie są zatwierdzane. Właściciel ma podgląd.
4. Gdy właściciela nie ma, zatwierdza Krystian (`ApprovalDelegate` z datą końca).
5. Wysłanie bez szefa: prawo `offers.send_unapproved`, obowiązkowy powód, natychmiastowa wiadomość do właściciela, trwały wpis w dzienniku. System proponuje je 5 minut przed terminem klienta, ale nigdy nie wysyła sam.
6. Blokada i wyjątek działają w API, a nie tylko na ekranie.
7. Zatwierdzenie dotyczy konkretnej wersji. Zmiana treści je unieważnia.
8. Oferta ma jednego prowadzącego i dowolną liczbę pomagających. Zapis jest osobny dla pozycji, z numerem wersji, odświeżanie co kilka sekund.

## Odrzucone

- **Automatyczne wysłanie po czasie.** Właściciel może właśnie poprawiać cenę, a błędnej oferty nie da się cofnąć.
- **Wysyłka bez powodu.** Wyjątek szybko stałby się zwykłą drogą.

## Skutki

- Klient dostaje odpowiedź na czas także wtedy, gdy właściciel jest nieosiągalny.
- Gdy Krystiana też nie ma, nikt nie wyśle pełnej oferty bez zatwierdzenia (K19).
- Mierzymy czas decyzji i liczbę ofert wysłanych bez szefa. Gdy w miesiącu wychodzi tak więcej niż co piąta oferta, wracamy do zasad.
