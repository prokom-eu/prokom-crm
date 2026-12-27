---
name: pr
description: "Otwiera pull request dla bieżącej gałęzi, klasyfikuje ryzyko, włącza automatyczne scalenie po zielonych sprawdzeniach albo oznacza PR do decyzji Krystiana. Użyj zawsze, gdy zmiana jest gotowa do scalenia."
argument-hint: "[opcjonalnie: tytuł PR]"
---

Doprowadzasz bieżącą gałąź do scalonego PR. Tytuł (jeśli podany): $ARGUMENTS

## 1. Warunki wstępne

1. Jesteś na gałęzi innej niż `main`. `git status` jest czysty poza plikiem `.pr-body.md`.
2. `make check` przeszedł po ostatnim commicie. Jeśli nie biegł, uruchom teraz.
3. Gałąź zawiera aktualny main: `git fetch origin && git merge origin/main`. Konflikt rozwiąż, uruchom `make check-fast`.

## 2. Klasyfikacja

Uruchom `node scripts/pr-merge.mjs --classify`. Skrypt porównuje zmienione pliki z listą „stop” z `docs/15-praca-autonomiczna.md` i zwraca `auto` albo `stop` z powodami.

- `auto`: PR scala się sam po zielonych sprawdzeniach.
- `stop`: PR dostaje etykietę `czeka-na-krystiana` i **nie jest scalany**. Nie omijaj tej decyzji dzieleniem zmiany ani zmianą ścieżek.

Jeśli sam widzisz powód z listy „stop”, którego skrypt nie wykrył (na przykład zmiana zasady liczenia zysku), potraktuj PR jako `stop`.

## 3. Pull request

1. `git push -u origin <gałąź>`
2. `gh pr create --base main --title "<typ(zakres): opis po polsku>" --body-file .pr-body.md`

Treść według `.github/pull_request_template.md`: co i dlaczego, krok i mapa KA → testy, dowód (`make check`, zrzuty), ryzyko i jak cofnąć, uwagi i dług. Tytuł w formacie Conventional Commits, bo squash użyje go jako komunikatu commita.

## 4. Scalenie

- `auto`: `node scripts/pr-merge.mjs <numer>`. Skrypt sprawdza, czy repozytorium wymaga sprawdzeń. Jeśli tak, włącza automatyczne scalenie (squash, usunięcie gałęzi) i kończy od razu: GitHub scali PR, gdy sprawdzenia przejdą. Jeśli nie, czeka na wynik sprawdzeń i scala dopiero po zielonym.
- `stop`: `gh pr edit <numer> --add-label czeka-na-krystiana`, dopisz pytanie do `docs/16-otwarte-kwestie.md` w osobnym, małym PR i przejdź do innej pracy.

Nie czekaj bezczynnie na CI. Po włączeniu automatycznego scalenia weź następne zadanie. Wróć, gdy `gh pr view <numer> --json state,mergeStateStatus` pokaże wynik albo gdy przyjdzie powiadomienie.

## 5. Gdy sprawdzenia są czerwone

`/napraw-ci <numer>`. Nigdy nie ponawiaj sprawdzeń „na szczęście”, nie wyłączaj testu i nie obniżaj progu.

## 6. Po scaleniu

1. `git switch main && git pull --ff-only`
2. Sprawdź ostatni bieg na main: `gh run list --branch main --limit 3`. Czerwony main: `/napraw-ci main`, zanim zrobisz cokolwiek innego.
3. Usuń lokalną gałąź i worktree, jeśli był.

## Czego nie robisz

- Nie scalasz PR z etykietą `czeka-na-krystiana` ani cudzych PR.
- Nie używasz `--admin`, force-push ani scalania z pominięciem sprawdzeń.
- Nie dodajesz ani nie zdejmujesz etykiety `zgoda-krystiana`. Robi to tylko Krystian.
