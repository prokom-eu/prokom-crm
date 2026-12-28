---
name: fala
description: "Prowadzi całą falę z docs/14-plan-realizacji.md: układa kroki według zależności, przydziela je budowniczym w osobnych worktree, pilnuje scalania i zielonego main, kończy dziennikiem fali."
argument-hint: "[id fali, np. 0 albo 1A] [opcjonalnie: liczba budowniczych, domyślnie 3]"
disable-model-invocation: true
---

Prowadzisz falę: **$ARGUMENTS**

Jesteś sesją prowadzącą. Sam nie piszesz kodu klocków. Twoja praca to kolejność, pliki wspólne, scalanie i jakość.

## 1. Przygotuj

1. Przeczytaj `docs/14-plan-realizacji.md` (cała fala), `docs/15-praca-autonomiczna.md` i `docs/16-otwarte-kwestie.md`.
2. Zbuduj listę kroków fali z polami: status, „Zależy od”, „Obszar”, „Wymaga człowieka”.
3. Sprawdź stan: `git switch main && git pull --ff-only`, `gh pr list`, `gh run list --branch main --limit 3`. Czerwony main naprawiasz najpierw.
4. Załóż albo wznów dziennik `docs/odbiory/fala-<id>-dziennik.md`: tabela kroków, PR, stan, pytania.

## 2. Pętla

Powtarzaj, aż wszystkie kroki są „zakończone” albo zablokowane:

1. **Wybierz gotowe kroki**: zależności zakończone, bez blokady człowieka.
2. **Ułóż tory**: kroki o rozłącznych „Obszarach” mogą iść równolegle. Kroki dotykające tego samego klocka idą po kolei. Najwyżej tylu budowniczych naraz, ilu podano (domyślnie 3).
3. **Pliki wspólne najpierw**: jeśli kroki potrzebują nowej zależności, wpisu w `config/`, zmiany w `core/` albo w CI, zrób to sam w małym PR przygotowawczym i scal go, zanim wystartują budowniczowie.
4. **Przydziel**: uruchom subagenta `budowniczy` dla każdego toru z poleceniem „Zrealizuj krok <id> według skilla krok” oraz z tym, co ustaliłeś (założenia, gotowe pliki wspólne). Budowniczy pracuje w swoim worktree i kończy scalonym PR albo opisem blokady.
5. **Odbierz**: gdy budowniczy wraca, przeczytaj wynik, sprawdź `gh pr view <nr>` i stan main. Zaktualizuj dziennik i status kroku. Potem `/opracowanie krok <id>`, a po ostatnim kroku etapu także `/opracowanie etap <id>`.
6. **Konflikty**: jeśli PR przestał być scalalny, wróć z nim do tego samego budowniczego: `git merge origin/main`, rozwiązanie, `make check`, push. Migracje rozwiązuj według `.claude/rules/migrations.md`.
7. **Co trzy scalone PR** uruchom na main pełne `make check` i `make e2e` lokalnie albo sprawdź bieg `main` w CI. Dwa PR zielone osobno mogą zepsuć się razem.

## 3. Jakość w trakcie

- Co kilka kroków uruchom subagenta `code-reviewer` na całym diffie fali względem jej początku: szukamy rozjazdu architektury, nie literówek.
- Pilnuj czasu CI: `node scripts/ci-czasy.mjs`. Jeśli mediana PR rośnie ponad 5 minut, następny PR to przyspieszenie testów, a nie nowa funkcja.
- Pytania do Krystiana zbieraj w `docs/16-otwarte-kwestie.md`. Jedno pytanie = jedna decyzja z opcjami i rekomendacją.

## 4. Koniec

Zatrzymaj się, gdy:
- wszystkie kroki fali są „zakończone”: uruchom `node scripts/opracowanie.mjs --brak`, uzupełnij braki i zakończ poleceniem `/odbior <id>`,
- zostały tylko kroki zablokowane przez człowieka albo PR z etykietą `czeka-na-krystiana`: zapisz w dzienniku, czego dokładnie potrzebujesz, i zakończ,
- main jest czerwony i dwie próby naprawy zawiodły: cofnij ostatni PR, zapisz przyczynę, zakończ.

Na koniec jeden akapit: ile kroków, ile PR, co czeka na Krystiana. Pod nim instrukcja startu tego, co następne, według skilla `krok` §6.
