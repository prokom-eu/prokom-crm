# Długa sesja: cała fala

Jedna sesja prowadzi falę od pierwszego kroku do raportu odbioru. Sama dzieli pracę między budowniczych w osobnych worktree.

Uruchomienie w trybie auto (ustawienia trybu: `START-TUTAJ.md`):

```
claude --permission-mode auto --settings infra/claude/tryb-auto.json
```

Polecenie:

```
/fala 0
```

Albo z warunkiem końca, który Claude Code sam sprawdza po każdej turze:

```
/goal Wszystkie kroki fali 0 z docs/14-plan-realizacji.md, które nie czekają na Krystiana, mają status „zakończony” z numerem PR, main jest zielony, a raport docs/odbiory/fala-0-odbior.md jest scalony. Pracuj skillem /fala 0. Zatrzymaj się wcześniej, jeśli main jest czerwony i dwie próby naprawy zawiodły, albo po 150 turach.
```

Bez okna, z terminala albo w tle:

```
claude -p "/fala 1A" --permission-mode auto --settings infra/claude/tryb-auto.json
```

Co sprawdzić w trakcie, bez przerywania sesji:

- `gh pr list --label czeka-na-krystiana`: co czeka na Twoją decyzję,
- `docs/odbiory/fala-<id>-dziennik.md`: stan kroków,
- `gh run list --branch main --limit 5`: czy main jest zielony.

Jak odpowiedzieć na PR z etykietą `czeka-na-krystiana`: przeczytaj opis, nadaj etykietę `zgoda-krystiana`. Zmiany podaj bezpośrednio w sesji. Sesja scali PR przy następnym podejściu.
