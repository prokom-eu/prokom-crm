# ADR 0004: Kontrakt API w repozytorium, typy generowane i niecommitowane

**Status:** obowiązuje · **Data:** 2026-12-27 · **Decyzja:** Krystian Potaczek

## Kontekst

Frontend i backend muszą zgadzać się co do kształtu danych. W aplikacji ofert commitowane były i schemat, i wygenerowane typy TypeScript, co dawało duże różnice w PR i konflikty przy pracy równoległej.

## Decyzja

`shared/openapi.yaml` generuje drf-spectacular i jest w repozytorium. Sprawdzenie `api-contract` pilnuje, żeby odpowiadał backendowi. Typy TypeScript powstają z niego poleceniem `pnpm gen:api` przed sprawdzeniem typów i nie są commitowane.

## Konsekwencje

- Job frontendu nie potrzebuje Pythona: bierze schemat z repozytorium.
- Zmiana API jest widoczna w PR jako zmiana jednego czytelnego pliku.
- Dwa PR zmieniające to samo miejsce API dają konflikt w Git, czyli wcześnie.
- Po zmianie endpointu trzeba uruchomić `make gen-api`; hook i `make check` o tym przypominają.

## Alternatywy odrzucone

- Typy pisane ręcznie: rozjazd jest kwestią czasu.
- Typy commitowane: szum w PR i konflikty.
- Schemat generowany tylko w CI: frontend nie mógłby pracować bez uruchomionego backendu.

## Jak sprawdzimy, że decyzja była dobra

Brak błędów „pole nie istnieje” wykrytych dopiero w przeglądarce. Konflikty w `openapi.yaml` rozwiązuje ponowne wygenerowanie.
