# E-sklep i Sklep stacjonarny

Działy są w planie jako fale 1E i 5S. Zanim ruszą, odebrana musi być fala 1A. Plansze są w `prywatne/ekrany/premium/`, a wzór wiadomości do hurtowni w `prywatne/zrodla/dostawca-e-sklepu.md`.

## Budowa

```
/fala 1E
```

albo krok po kroku:

```
/krok 1E.1

Zanim napiszesz kod, przeczytaj docs/23-e-sklep.md §1–§4, §6, §9 i obejrzyj plansze ES-Start, ES-Zamowienia, ES-Zamowienie z prywatne/ekrany/premium/zrzuty/. Zakup i zysk są poufne: najpierw napisz test, że osoba bez prawa ich nie dostaje. PR z liczeniem zysku wyprowadź ze szkicu dopiero po przeglądach, wtedy dam etykietę zgoda-krystiana.
```

Sklep stacjonarny, pierwszy etap bez Subiekta:

```
/fala 5S-1
```

## Zmiana kontraktu ze sklepem

Najpierw zmienia się strona, która przyjmuje dane. Katalog `shared/crm-contract/` musi być identyczny w obu repozytoriach.
