# Nowy wygląd i krok 0.6

Warunek: krok 0.5 zakończony, a jego PR scalone (`git log origin/main`). Plansze leżą w `prywatne/ekrany/premium/`.

## Budowa kroku 0.6

```
/krok 0.6

Zrób cztery części po kolei, każdą jako osobny PR: A tokeny i komponenty, B osobiste ustawienia, C logowanie, D powłoka z menu i paskiem.

Zanim napiszesz kod, przeczytaj docs/17-wyglad.md, docs/22-pasek.md §1–3 i ADR 0013, a potem obejrzyj plansze L-Zespol, Oferty, Pasek-Start, Pasek-Szukaj, Stany, Wyglad, Motyw-Noc, T-Wiecej i T-Wyglad z prywatne/ekrany/premium/zrzuty/.

Plansze to wzór układu i zachowania. Nie kopiuj z nich kodu i niczego z katalogu prywatne/ nie dodawaj do Gita. Kolory bierz z prywatne/ekrany/premium/tokens.css, ale plik w repozytorium napisz sam, z nazwami z docs/17.

Po każdej części pokaż zrzuty 1440 i 390 px w trybie jasnym i ciemnym obok planszy i wypisz różnice. Nie dodawaj dowolnych kolorów, teł, przestawiania menu ani kafli: to fala 1B.
```

## Dalej, po 0.6

```
/fala 0-B
```

Potem etapy według tabeli w `docs/14-plan-realizacji.md`: 0-C, 0-D, próby 0-F i `1A-1`. Każdy ekran porównujesz z planszą z mapy w `docs/17-wyglad.md` §7.

## Gdy ekran odbiega od planszy

```
Porównaj <ekran> z prywatne/ekrany/premium/zrzuty/<plansza>.jpg w obu trybach, 1440 i 390 px.
Wypisz różnice w trzech grupach: układ, odstępy i wielkości, zachowanie. Popraw pierwsze dwie.
Różnicy w zachowaniu nie poprawiaj, jeśli wynika z dokumentu dziedzinowego: dokument wygrywa z planszą. Zapisz ją w PR.
```
