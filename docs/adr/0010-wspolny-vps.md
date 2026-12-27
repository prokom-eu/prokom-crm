# ADR 0010: System stoi na obecnym serwerze firmy

**Status:** obowiązuje · **Data:** 2026-12-27 · **Decyzja:** Krystian Potaczek

## Kontekst

Firma ma już serwer VPS, na którym działają jej strony. Bramka 7 w `09-bezpieczenstwo-rodo.md` wymaga osobnego serwera albo świadomej, zapisanej decyzji. To jest ta decyzja.

## Decyzja

PRO-KOM System i Strefy działają na obecnym VPS jako osobne stosy: `prokom-crm-prod` i `prokom-crm-staging`. Dotyczy to także produkcji z prawdziwymi danymi (potwierdzone 27.12.2026). Szczegóły i kolejność: `docs/20-wdrozenie-vps.md`.

Warunki, bez których ta decyzja nie obowiązuje:

1. Własna baza, własny Redis, własna sieć i własne sekrety. Żadnego współdzielenia ze stronami.
2. Do wspólnego Nginx podłączony jest tylko jeden kontener wejściowy. Baza i Redis nie mają portów na serwerze.
3. Każdy kontener ma limit pamięci i limit logów.
4. Obrazy powstają w GitHub Actions. Na serwerze niczego nie budujemy.
5. Kopie są szyfrowane, poza serwerem i u innego dostawcy, a odtworzenie jest sprawdzone.
6. Claude Code nie łączy się z serwerem. Wdrożenie uruchamia Krystian.
7. Przed prawdziwymi danymi serwer spełnia `docs/20-wdrozenie-vps.md` §8, a żadna aplikacja na nim nie ma otwartej uwagi krytycznej ani wysokiej.

## Konsekwencje

- Brak nowego kosztu serwera na start i jedno miejsce do pilnowania.
- Wspólne ryzyko: awaria serwera zatrzymuje strony i system jednocześnie, a włamanie do jednej aplikacji zagraża pozostałym. Dlatego warunki 1–3 i testy bezpieczeństwa z `09` nie są opcjonalne.
- Zasoby dzielimy z produkcją stron, więc przed każdą falą sprawdzamy pamięć i dysk.

## Kiedy przenosimy system na osobny serwer

Wystarczy jeden powód: dysk regularnie powyżej 70%; mniej niż 2 GB dostępnej pamięci w godzinach pracy; start płac i poczty (fala 2), jeśli zewnętrzny test wskaże wspólny serwer jako ryzyko; otwarcie Strefy dla wszystkich firm (fala 4). Stos jest osobny, więc przenosiny to kopia bazy i plików oraz zmiana DNS.

## Alternatywy odrzucone

- Osobny serwer od pierwszego dnia: bezpieczniejszy, ale kosztuje, zanim system zacznie pracować. Wracamy do niego przy powodach wyżej.
- Serwer w biurze: firma traci system przy awarii prądu albo łącza.

## Jak sprawdzimy, że decyzja była dobra

Przez pierwsze trzy miesiące żadna przerwa stron nie wynika z pracy systemu i odwrotnie.
