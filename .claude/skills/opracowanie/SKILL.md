---
name: opracowanie
description: "Pisze prywatne opracowanie inżynierskie zakończonego kroku, etapu albo fali i składa je do PDF w prywatne/opracowania. Użyj po każdym zakończonym kroku, po ostatnim kroku etapu i po odbiorze fali, bez pytania, oraz gdy Krystian prosi o rozwinięcie fragmentu."
argument-hint: "[krok 0.3 | etap 0-B | fala 0] [opcjonalnie: co rozwinąć]"
---

Piszesz opracowanie: **$ARGUMENTS**

Czytelnikiem jest Krystian: zna Pythona, Django i Next.js, chce umieć samodzielnie obronić i utrzymać ten kod. Opracowanie uczy na własnym projekcie. Nie jest raportem sukcesu.

## 1. Zbierz fakty

1. `node scripts/opracowanie.mjs --sciezka <rodzaj> <id>` podaje plik do napisania. Leży w głównym katalogu repozytorium, także gdy pracujesz w worktree. Jeśli plik już jest, przeczytaj go i popraw, zamiast pisać od zera.
2. Krok: sekcja kroku w `docs/14-plan-realizacji.md`, jego PR (`gh pr view <nr>`, `gh pr diff <nr>`), testy, wpisy w `docs/16-otwarte-kwestie.md`.
3. Etap i fala: istniejące opracowania kroków z tabeli „Etapy” w `docs/14`, dziennik i raport z `docs/odbiory/`. Nie sklejaj ich: pokaż, jak części działają razem i co zmieniło się po drodze.

Fakty bierz z kodu i wyników poleceń. Czego nie sprawdziłeś, nazwij niesprawdzonym.

## 2. Napisz

Plik zaczyna się od `# <tytuł>` i jednego akapitu: co, kiedy, numery PR, stan (scalone albo czeka na zgodę). Potem dokładnie te rozdziały `##`, w tej kolejności. Skrypt nie złoży PDF, gdy któregoś brakuje. Gdy rozdział nie dotyczy zmiany, napisz jedno zdanie dlaczego.

1. `## Co powstało`: efekt, potem mapa plików.
2. `## Jak to działa`: jeden konkretny przykład przeprowadzony od wejścia do wyniku, przez prawdziwe funkcje.
3. `## Najważniejszy kod`: trzy do pięciu fragmentów z repozytorium, ze ścieżką i wyjaśnieniem, dlaczego tak.
4. `## Decyzje i powody`: wybór, odrzucona możliwość, koszt wyboru.
5. `## Zmiany w bazie i API`
6. `## Zabezpieczenia`: przed czym chroni, jaki test próbuje to obejść.
7. `## Testy`: co udowadniają i czego nie udowadniają.
8. `## Problemy po drodze`: objaw, przyczyna, naprawa.
9. `## Dług`
10. `## Jak sprawdzić`: polecenia i oczekiwany wynik, do 10 minut.
11. `## Pojęcia do nauki`: pojęcie, jedno zdanie, gdzie w tym kodzie je widać. Na końcu trzy pytania sprawdzające.

Język prosty, po polsku. Działa zwykły Markdown: nagłówki, akapity, listy, tabele, cytaty, bloki kodu, pogrubienie, linki. Obrazy i HTML nie. Bez haseł, kluczy, zawartości plików środowiska i danych klientów, mimo że plik jest prywatny.

Objętość: krok 3–8 stron, etap i fala do 12.

## 3. Złóż i sprawdź

1. `node scripts/opracowanie.mjs <rodzaj> <id>` składa PDF.
2. Obejrzyj PDF narzędziem Read (bez parametru `pages`, z nim wymaga dodatkowego programu): czy tabele i kod się mieszczą.
3. `node scripts/opracowanie.mjs --brak` pokazuje, czego jeszcze brakuje. Braki po zakończonych krokach uzupełnij.

## Granice

- Plik zostaje na komputerze. Nie dodawaj go do Gita, nie przepisuj do PR, dokumentacji ani zgłoszeń i nie publikuj w żadnej usłudze. Pilnuje tego `scripts/blokada-prywatne.mjs`.
- Opracowanie niczego nie zmienia w kodzie ani dokumentacji. Znaleziony błąd: osobny PR albo wpis w `docs/16-otwarte-kwestie.md`.
