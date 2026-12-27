# Naprawa czerwonego CI

Czerwony PR:

```
/napraw-ci 123
```

Czerwony main (pierwszeństwo przed każdą inną pracą):

```
/napraw-ci main
```

Gdy chcesz tylko diagnozy, bez zmian:

```
Sprawdź, dlaczego PR 123 jest czerwony. Podaj job, krok, komunikat i przyczynę w jednym zdaniu. Niczego nie zmieniaj.
```

Gdy CI zrobiło się wolne:

```
Uruchom make ci-czasy. Jeśli mediana PR przekracza 5 minut, znajdź trzy najwolniejsze miejsca (pytest --durations=20, czasy kroków w gh run view) i zaproponuj przyspieszenie w jednym PR. Zmiana w .github/ jest na liście „stop”.
```
