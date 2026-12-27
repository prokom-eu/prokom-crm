---
name: napraw-ci
description: "Diagnozuje i naprawia czerwone sprawdzenia na pull requeście albo na main, bez osłabiania testów. Użyj, gdy CI jest czerwone."
argument-hint: "[numer PR albo słowo main]"
---

Naprawiasz czerwone CI dla: **$ARGUMENTS**

## 1. Zobacz, co naprawdę padło

1. PR: `gh pr checks <nr>` i `gh run view <id-biegu> --log-failed`. Main: `gh run list --branch main --limit 5`, potem to samo.
2. Nazwij przyczynę jednym zdaniem, zanim cokolwiek zmienisz: który job, który krok, jaki komunikat.
3. Czerwone sprawdzenie `zgoda`: przeczytaj log. „Ten PR czeka na etykietę” to nie błąd, tylko oczekiwanie na decyzję Krystiana: niczego nie naprawiaj i zajmij się czymś innym. Każdy inny komunikat to awaria samego sprawdzenia: ponów bieg raz (`gh run rerun <id> --failed`). Czerwony `CodeQL` naprawiasz w kodzie; fałszywy alert opisujesz w PR, a zamyka go Krystian.
4. Rozpoznaj rodzaj:
   - **kod albo test**: błąd odtwarza się lokalnie tym samym celem `make`,
   - **scalenie**: PR był zielony, a po scaleniu z innym zmienił się wynik (migracje, kontrakt API, wspólny plik),
   - **środowisko**: pobieranie zależności, pamięć podręczna, usługa w CI,
   - **niestabilny test**: raz przechodzi, raz nie.

## 2. Odtwórz lokalnie

Uruchom dokładnie ten cel, który padł: `make check-backend`, `make check-frontend`, `make check-api-contract` albo `make check-secrets`. Jeśli lokalnie przechodzi, porównaj wersje narzędzi i zmienne środowiska z `.github/workflows/ci.yml`.

## 3. Napraw przyczynę

- Kod albo test: popraw kod. Test zmieniasz tylko wtedy, gdy to test był błędny, i piszesz w PR dlaczego.
- Scalenie: `git merge origin/main`, rozwiąż, `make check`. Migracje według `.claude/rules/migrations.md`.
- Środowisko: jedno ponowienie (`gh run rerun <id> --failed`) jest dozwolone. Drugi raz ten sam błąd to już problem do naprawy w konfiguracji CI (lista „stop”: PR z etykietą `czeka-na-krystiana`).
- Niestabilny test: znajdź źródło (czas, kolejność, wspólny stan, sieć) i usuń je. Jeśli nie znajdziesz w rozsądnym czasie, przenieś test pod znacznik `slow` z komentarzem `why:` i załóż zgłoszenie `gh issue create` z etykietą `niestabilny-test`. Nigdy nie ponawiaj do skutku.

Zakazane: wyłączanie testu, obniżanie progu pokrycia, `# noqa`, `eslint-disable`, `--no-verify`, usuwanie sprawdzenia z CI.

## 4. Czerwony main

Main ma pierwszeństwo przed każdą inną pracą.

1. Ustal, który PR go zepsuł: `gh run list --branch main` i `git log --oneline -10`.
2. Jeśli poprawka jest oczywista i mała, zrób PR naprawczy przez `/pr`.
3. Jeśli nie jest oczywista, cofnij: `git revert <sha>` na gałęzi, `/pr` z tytułem `revert: …`. Naprawę zrób potem spokojnie w nowym PR.
4. Dopisz jedno zdanie do `docs/odbiory/` w dzienniku bieżącej fali: co się stało i co zmieniamy, żeby nie wróciło.

## 5. Zakończ

Podaj: przyczynę, co zmieniłeś, wynik `make check`, numer PR. Jeśli błąd ujawnił lukę w testach lub w CI, dopisz propozycję do `docs/90-pomysly-pozniej.md`.
