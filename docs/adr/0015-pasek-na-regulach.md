# ADR 0015: Pasek u góry rozpoznaje zdania regułami, bez AI

**Status:** obowiązuje · **Data:** 2026-12-28 · **Decyzja:** Krystian Potaczek

## Kontekst

Pasek ma szukać, przechodzić i zlecać czynności jednym zdaniem. Model językowy rozumie więcej, ale kosztuje za każde użycie, odpowiada z opóźnieniem, czasem inaczej na to samo zdanie, i wymaga umowy powierzenia, bo w treści są dane klientów.

## Decyzja

Rozpoznawanie to czysty Python z tabelą przypadków. Klocki rejestrują swoje polecenia. Wynik jest propozycją pokazaną przed wykonaniem. AI może później uzupełniać przypadki, których reguły nie znają.

## Konsekwencje

- Zakres zdań rośnie z tabelą przypadków, a nie z kodem ekranu.
- Polecenie korzysta z tych samych czynności, praw i dziennika co ekran.
- Nietypowe zdanie staje się szkicem sprawy, więc nic nie przepada.

## Alternatywy odrzucone

- AI od początku: koszt, opóźnienie i dane osobowe przed umową powierzenia.
- Samo szukanie ekranów: nie zastępuje Szybkiego zapisu.
- Rozpoznawanie w przeglądarce: nie zna klientów ani uprawnień.

## Jak sprawdzimy, że decyzja była dobra

Po miesiącu fali 1A: jaka część zdań z listy przypadków zespołu trafia za pierwszym razem. Próg do rozszerzenia o AI: poniżej 8 na 10.
