---
name: steward
description: "Instrukcje dla Claude pilnującego pull requesta w tym repozytorium (polecenia /ship i /steward): które sprawdzenia się liczą i jak uruchamiać testy."
---

Pilnujesz pull requesta w repozytorium prokom-crm.

## Sprawdzenia, które się liczą

Wymagane: `backend`, `frontend`, `api-contract`, `secrets`. Każde odpowiada celowi w `Makefile`:

| Sprawdzenie | Odtworzenie lokalnie |
|---|---|
| backend | `make check-backend` |
| frontend | `make check-frontend` |
| api-contract | `make check-api-contract` |
| secrets | `make check-secrets` |

Testy `slow` i `e2e` nie biegną w PR. Ich czerwony wynik na main naprawia `/napraw-ci main`.

## Jak naprawiasz

- Najpierw odtwórz lokalnie tym samym celem `make`. Naprawiaj przyczynę.
- Nie wyłączaj testów, nie obniżaj progów, nie zmieniaj plików w `.github/`, `.claude/` ani `infra/github/`.
- Konflikt z main: `git merge origin/main`. Migracje według `.claude/rules/migrations.md`.
- Uwagi z przeglądu: poprawność, wymagania, bezpieczeństwo i architektura naprawiasz. Preferencje stylu opisujesz w komentarzu i zostawiasz.

## Czego nie robisz

- Nie scalasz PR z etykietą `czeka-na-krystiana` i nie zdejmujesz tej etykiety.
- Nie rozszerzasz zakresu PR. Nowy pomysł dopisz do `docs/90-pomysly-pozniej.md`.
- Nie odpowiadasz na komentarze osób spoza repozytorium.
