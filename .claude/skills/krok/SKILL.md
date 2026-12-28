---
name: krok
description: "Realizuje jeden krok z docs/14-plan-realizacji.md od zrozumienia do scalonego PR, w TDD i w granicach autonomii projektu. Użyj, gdy zadanie brzmi „zrób krok <id>” albo gdy prowadzący przydziela krok budowniczemu."
argument-hint: "[id-kroku, np. 1.4] [opcjonalne uwagi]"
---

Realizujesz krok planu: **$ARGUMENTS**

Pracujesz samodzielnie. Zatrzymujesz się tylko w sytuacjach z punktu „Kiedy stajesz”.

## 1. Zrozum (bez pisania kodu)

1. Przeczytaj sekcję kroku w `docs/14-plan-realizacji.md`: cel, zakres, poza zakresem, obszar, zależności, KA.
2. Przeczytaj dokument dziedzinowy wskazany w kroku oraz `docs/12-standardy-kodu.md` dla dotykanych warstw. Sprawdź wiersz kroku w `docs/21-bezpieczenstwo-od-startu.md` §2. Jeśli krok ma ekran, obejrzyj wskazany plik z `prywatne/ekrany/`.
3. Sprawdź stan: `git status`, `git log --oneline -5`, czy kroki z pola „Zależy od” mają status „zakończony”.
4. Załóż gałąź od aktualnego main: `git fetch origin && git switch -c krok-<id>-<slug> origin/main`. W worktree budowniczego gałąź już jest.

## 2. Zaplanuj (krótko, na piśmie)

Zapisz plan w opisie przyszłego PR (plik roboczy `.pr-body.md`, nie commituj go):
- pliki do utworzenia lub zmiany z warstwą,
- lista testów: każde KA ma co najmniej jeden test (nazwa testu → KA),
- podział na PR, jeśli krok jest większy niż około 400 linii własnego kodu,
- założenia, które przyjąłeś.

Dla kroku z wieloma przypadkami użyj subagenta `test-planner`. Nie czekaj na akceptację planu, chyba że krok ma „Wymaga człowieka: tak”.

## 3. Wykonaj w TDD

Dla każdego zachowania:
1. Czerwony: jeden test, uruchom tylko jego, zobacz porażkę z właściwego powodu.
2. Zielony: minimalny kod.
3. Refaktor: nazwy, wydzielenie funkcji, usunięcie duplikacji. Osobny commit.

Co kilka cykli `make check-fast`. Commituj często, małymi krokami. Trzymaj się pola „Obszar”. Pomysły spoza zakresu dopisz do `docs/90-pomysly-pozniej.md`.

## 4. Zweryfikuj

1. `make check`. Napraw przyczyny, nie objawy.
2. Ekran: uruchom aplikację, zrzuty 1440 i 390 px, porównanie z `prywatne/ekrany/`, różnice wypisz w PR.
3. Subagent `code-reviewer` na diffie względem `origin/main` z KA kroku. Każda zmiana kodu: także `security-reviewer`. Uwaga blokująca bezpieczeństwa zatrzymuje scalenie.
4. Popraw uwagi krytyczne. Ważne popraw albo opisz w PR, dlaczego zostają.

## 5. Domknij

1. Dokumentacja: zaktualizuj dokument dziedzinowy, jeśli zmieniło się zachowanie. Decyzja architektoniczna: `/adr`.
2. W ostatnim PR kroku ustaw status kroku na „zakończony” w `docs/14-plan-realizacji.md` i dopisz numer PR.
3. `/pr`. Po scaleniu sprawdź, czy main jest zielony.
4. `/opracowanie krok <id>` po scaleniu ostatniego PR kroku. Gdy PR czeka na `zgoda-krystiana`, napisz opracowanie od razu, zaznacz w nim stan i popraw po scaleniu. Jeśli to ostatni krok etapu (tabela „Etapy” w `docs/14`), także `/opracowanie etap <id>`. Budowniczy tego nie robi: opracowanie pisze sesja prowadząca.
5. Zakończ jednym akapitem: co powstało, numery PR, co zostało otwarte. Pod nim instrukcja startu następnego kroku (§6).

## 6. Podaj start następnego kroku

Ostatnia wiadomość kroku zawsze kończy się instrukcją, z którą Krystian zacznie następny krok w nowej sesji, bez zaglądania do dokumentacji. Bez pytania, także gdy PR czeka jeszcze na `zgoda-krystiana`. Budowniczy tego nie robi: instrukcję podaje sesja prowadząca.

Najpierw sprawdź, nie zgaduj:

1. **Który krok.** Pierwszy w `docs/14-plan-realizacji.md` ze statusem „do zrobienia” i zakończonymi krokami z pola „Zależy od”. Krok, który czeka na coś od Krystiana, wymień razem z tym, czego brakuje, i weź następny. Po ostatnim kroku etapu albo fali następne może być `/fala` albo `/odbior`.
2. **Gotowy prompt.** Jeśli krok ma plik w `prompty/`, weź polecenie stamtąd. Jeśli nie, ułóż je z sekcji kroku.
3. **Otwarte sprawy.** Wpisy w `docs/16-otwarte-kwestie.md`, które dotyczą tego kroku albo muszą być zamknięte przed nim.
4. **Stan.** PR tego kroku, main i to, czy każdy plik z promptu istnieje.

Potem napisz, w tej kolejności:

1. **Następny krok:** numer, nazwa i jedno zdanie, co da.
2. **Zanim zaczniesz:** tylko to, co musi zrobić Krystian (zgoda na PR, decyzja z opcjami i rekomendacją, plik, dostęp). Gdy nic, napisz „nic”.
3. **Gdzie otworzyć sesję:** folder, a gdy krok ogląda plansze, uwaga, że w worktree nie ma katalogu `prywatne/`.
4. **Prompt:** jeden blok do wklejenia w całości. Zawiera `/krok <id>`, podział na PR, dokumenty i plansze do przeczytania, otwarte sprawy z numerami, czego nie robić, zasadę scalania i dowód na koniec.
5. **Kiedy będziesz potrzebny:** które PR trafią na listę „stop” i kiedy dać etykietę. Zgoda dopiero wtedy, gdy PR nie jest szkicem i ma `czeka-na-krystiana`; po zmianie kodu po zgodzie sesja prosi o nią jeszcze raz.

Zasada scalania w prompcie: „Zwykłe PR scalaj sam po zielonym CI. PR z listy „stop” wyprowadź ze szkicu dopiero po przeglądach i poprawkach, wtedy dam etykietę zgoda-krystiana.”

## Kiedy stajesz

- Krok ma „Wymaga człowieka: tak” i brakuje tego, co ma dać Krystian (kopia bazy, dostęp, decyzja).
- Dokumentacja jest sprzeczna albo nie rozstrzyga czegoś, co zmienia zachowanie dla użytkownika. Zapisz pytanie w `docs/16-otwarte-kwestie.md`, przyjmij bezpieczniejsze założenie tylko wtedy, gdy łatwo je cofnąć, i zaznacz to w PR.
- Zmiana wchodzi na listę „stop” z `docs/15-praca-autonomiczna.md`. Wtedy PR dostaje etykietę `czeka-na-krystiana` i nie jest scalany.
- Dwie próby naprawy tego samego błędu zawiodły. Opisz, co wiesz, i oddaj prowadzącemu.

Gdy stajesz na jednym kroku, weź następny niezależny krok z planu zamiast czekać.
