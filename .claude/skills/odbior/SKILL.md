---
name: odbior
description: "Przygotowuje raport odbioru fali dla Krystiana: co powstało, dowody dla każdego kryterium akceptacji, jak sprawdzić ręcznie, co czeka na decyzję."
argument-hint: "[id fali, np. 0 albo 1A]"
disable-model-invocation: true
---

Przygotowujesz odbiór fali: **$ARGUMENTS**

Krystian sprawdza pracę dopiero teraz, więc raport ma mu to ułatwić, a nie przekonywać, że jest dobrze.

## 1. Zbierz fakty

1. Kroki fali i ich status z `docs/14-plan-realizacji.md`.
2. Scalone PR: `gh pr list --state merged --search "merged:>=<data startu fali>" --json number,title,mergedAt,labels`.
3. PR otwarte i z etykietą `czeka-na-krystiana`.
4. Stan main: `make check` i `make e2e` uruchomione teraz, na świeżym main. Podaj wynik i czas.
5. Czasy CI: `node scripts/ci-czasy.mjs --since <data startu fali>`.
6. Otwarte pytania z `docs/16-otwarte-kwestie.md`.

## 2. Sprawdź niezależnie

1. Subagent `code-reviewer` na diffie całej fali: zgodność z `docs/03-architektura.md`, granice klocków, dług.
2. Subagent `security-reviewer` na wszystkim, co dotyka uprawnień, logowania, danych osobowych i wyjść dla klienta.
3. Dla każdego KA wskaż test, który go sprawdza. KA bez testu to pozycja „nie spełnione”.
4. Uruchom aplikację na danych ćwiczebnych (`make seed`), przejdź ścieżki z kroków i zrób zrzuty 1440 i 390 px.

## 3. Napisz raport

Plik `docs/odbiory/fala-<id>-odbior.md`:

1. **Werdykt w jednym zdaniu**: gotowe do używania, gotowe z zastrzeżeniami albo niegotowe.
2. **Co powstało**: tabela krok → PR → status.
3. **Kryteria akceptacji**: tabela KA → test → wynik. Niespełnione na górze.
4. **Jak sprawdzić w 10 minut**: lista kliknięć od logowania, z oczekiwanym wynikiem każdego kroku.
5. **Czeka na Ciebie**: PR z etykietą `czeka-na-krystiana` i pytania, każde z opcjami i rekomendacją.
6. **Ryzyka i dług**: co zrobiono na skróty i dlaczego, co może zaboleć.
7. **Liczby**: liczba PR, mediana i p90 czasu CI, odsetek PR zielonych za pierwszym razem, ile razy main był czerwony.
8. **Czego nie sprawdziłem** i dlaczego.

Pisz prostym językiem. Żadnych przymiotników zamiast dowodów.

## 4. Zamknij

PR z raportem przez `/pr`. Potem `/opracowanie fala <id>` i `node scripts/opracowanie.mjs --brak`. Fala jest odebrana dopiero, gdy Krystian sam przejdzie punkt 4 raportu i odhaczy zadanie w Asanie. Do tego czasu następna fala nie rusza, poza krokami oznaczonymi w planie jako niezależne.
