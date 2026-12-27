# Start tutaj

Zestaw do budowy PRO-KOM System w Claude Code. Zawiera zasady, dokumentację, plan kroków, sprawdzenia i skrypty. Nie zawiera jeszcze kodu aplikacji: powstaje w kroku 0.1.

Przeczytaj ten plik raz, w całości. Zajmie około 15 minut, a pierwsze uruchomienie około godziny.

## 1. Co jest w środku

| Co | Gdzie |
|---|---|
| zasady dla Claude Code | `CLAUDE.md`, `.claude/rules/` (5 plików) |
| polecenia | `.claude/skills/`: `/krok`, `/pr`, `/fala`, `/napraw-ci`, `/odbior`, `/spike`, `/adr`, `/przeglad`, `/opracowanie` oraz zasady dla wbudowanego `/steward` |
| pomocnicy | `.claude/agents/`: budowniczy, recenzent kodu, recenzent bezpieczeństwa, planista testów |
| blokady | `.claude/settings.json`, `.claude/hooks/guard.mjs`, `infra/github/stop-paths.json` |
| dokumentacja i plan | `docs/` (23 dokumenty, 12 decyzji, katalog 39 funkcji, dokumentacja dla szefa w `prywatne/zrodla/`) |
| ekrany | `prywatne/ekrany/`: komplet 61 plansz systemu, telefonu i obu Stref, źródła HTML, mapa plansza → funkcja → krok |
| księga | `make ksiega` składa całą dokumentację w jeden plik do czytania albo do przekazania modelowi |
| sprawdzenia | `Makefile`, `.github/workflows/` |
| skrypty | `scripts/`: scalanie, pomiar CI, ustawienie repozytorium |
| gotowe polecenia startowe | `prompty/` |

## 2. Trzy sprawy przed startem

1. **Repozytorium na początku jest publiczne** (ADR 0011). Actions i reguły gałęzi są wtedy bezpłatne. Katalog `prywatne/` zostaje na Twoim komputerze: Git go pomija. Przełączenie na prywatne: przed krokiem 0.8.
2. **Dwanaście decyzji** w `docs/adr/`. To Twoje decyzje z naszych rozmów zapisane po inżyniersku. Przeczytaj je i popraw to, z czym się nie zgadzasz, zanim powstanie kod.
3. **Bezpieczeństwo działa od pierwszego kroku** (ADR 0012, `docs/21-bezpieczenstwo-od-startu.md`). Zanim wypchniesz kod, włącz w organizacji `prokom-eu` wymóg dwuskładnikowego logowania (Settings → Authentication security) i sprawdź, że dysk komputera jest zaszyfrowany. Resztę ustawia skrypt z punktu 4.

## 3. Czego potrzebujesz na komputerze

Git for Windows, GitHub CLI (`gh auth login` na koncie z dostępem do `prokom-eu`), Node.js 22, uv, pnpm, Docker Desktop, GNU make, aktualny Claude Code. To ten sam zestaw co przy aplikacji ofert.

## 4. Pierwsze uruchomienie

W katalogu z zestawem, w Git Bash:

```bash
git init -b main
git add -A
git ls-files prywatne                 # ma nie wypisać nic
git commit -m "chore: zestaw startowy prokom-crm"
gh repo create prokom-eu/prokom-crm --public --source . --remote origin --push
node scripts/ustaw-repo.mjs          # podgląd: etykiety, squash, reguła gałęzi main
node scripts/ustaw-repo.mjs --tak    # wykonanie
```

Kolejność ma znaczenie: pierwsze wypchnięcie idzie prosto do `main`, a reguła gałęzi dochodzi po nim. Skrypt ogranicza też komentarze i PR do współpracowników na 6 miesięcy.

Przeczytaj wynik skryptu: każdy wiersz „NIE UDAŁO SIĘ” oznacza zabezpieczenie, którego nie ma. Włącz je ręcznie w Settings → Advanced Security albo Settings → Actions, zanim ruszy krok 0.1.

Sprawdź, że pierwszy bieg na GitHubie jest zielony: `gh run list --limit 3`.

## 5. Tryb auto

Claude Code w trybie auto sam ocenia każde działanie. Domyślnie **nie pozwala scalać PR bez akceptacji człowieka**, a ustawień trybu nie czyta z repozytorium (to celowe zabezpieczenie). Twoją zgodę na scalanie skryptem zapisałem w `infra/claude/tryb-auto.json`. Wczytujesz ją przy uruchomieniu każdej sesji:

```bash
claude --permission-mode auto --settings infra/claude/tryb-auto.json
```

Nie kopiuj tych wpisów do `~/.claude/settings.json`. Tamten plik działa we wszystkich projektach, a zasada „wolno wypychać tylko do prokom-crm” zablokowałaby pracę nad stronami firmy.

Sprawdź wpisy poleceniami `claude auto-mode config` i `claude auto-mode critique`. Nazwy pól są zgodne z dokumentacją trybu auto z 27.12.2026 (https://code.claude.com/docs/en/auto-mode-config).

Niezależnie od trybu działają blokady z `.claude/settings.json` i hooka: bez wypychania do `main`, bez force-push, bez czytania `.env`, bez połączeń z serwerami, bez bezpośredniego `gh pr merge`.

## 6. Pierwsza sesja

```bash
claude --permission-mode auto --settings infra/claude/tryb-auto.json
```

i wklej polecenie z `prompty/00-start.md`. Sesja sprawdzi narzędzia i zrobi krok 0.1: szkielet aplikacji z zielonym CI.

Potem długie sesje: `/fala 0`, a po odbiorze `/fala 1A` (`prompty/02-sesja-dluga.md`).

## 7. Jak wygląda praca

1. Sesja bierze kroki z `docs/14-plan-realizacji.md`, pisze test, kod, robi przegląd i otwiera PR.
2. `scripts/pr-merge.mjs` klasyfikuje PR. Zwykła zmiana scala się po zielonych sprawdzeniach. Zmiana z listy „stop” dostaje etykietę `czeka-na-krystiana`.
3. Ty zaglądasz, kiedy chcesz: `gh pr list --label czeka-na-krystiana`, `docs/16-otwarte-kwestie.md`, dziennik w `docs/odbiory/`.
4. Na PR z etykietą odpowiadasz etykietą `zgoda-krystiana` (komentarz to za mało, bo repozytorium jest publiczne).
5. Po każdym kroku, etapie i fali powstaje opracowanie w PDF: `prywatne/opracowania/`. Jest tylko na Twoim komputerze, więc rób jego kopię.
6. Na końcu fali dostajesz raport z `/odbior` i sam przechodzisz 10 minut klikania.

Lista „stop” obejmuje to, czego nie da się cofnąć jednym `git revert` albo co dotyczy pieniędzy, bezpieczeństwa, danych klientów i samych zasad pracy. Pełna lista: `docs/15-praca-autonomiczna.md`.

## 8. Co musisz dostarczyć Ty

Bez tego sesja zrobi wszystko, co się da, i zatrzyma się na próbach. Lista z numerami: `docs/16-otwarte-kwestie.md`.

- do prób: kopia bazy Subiekta, potwierdzenie licencji Sfera, kopia albo eksport SeKaFi, testowa skrzynka, dostęp do testowego KSeF, trzy pliki z hurtowni,
- do klientów i ofert: klucz GUS, plik katalogu z prokombiznes.pl, wzór numeru oferty,
- odpowiedzi na pytania K4–K8.

Kopii baz i plików z cenami nie wkładaj do repozytorium ani do rozmowy z AI. Próby mają na to katalog poza Gitem.

## 9. Koszty, o których warto wiedzieć

- **Actions są bezpłatne, dopóki repozytorium jest publiczne.** Po przełączeniu na prywatne płacisz ponad kwotę z planu: `docs/13-ci-cd-i-pr.md` §6.
- **Budowniczowie równolegli zużywają limit Claude Code szybciej.** Trzech naraz to rozsądne maksimum. Przy krótkim limicie ustaw w `/fala` jednego albo dwóch.

## 10. Zanim trafią prawdziwe dane

Lista bramek: `docs/09-bezpieczenstwo-rodo.md` §1. Poza kodem zostają: serwer produkcyjny, kopie i próba odtworzenia, koperta awaryjna, zewnętrzny test bezpieczeństwa. W dniu pierwszych prawdziwych danych ustaw `liveData` na `true` w `infra/github/stop-paths.json`: od tej chwili migracje zmieniające istniejące dane wymagają Twojej zgody.

## 11. Czego ten zestaw nie zawiera

- Gotowego wdrożenia na serwer. Serwer jest wybrany (obecny VPS firmy, ADR 0010), a obrazy i skrypty powstają w kroku 0.15.
- Szczegółowych kroków fal 1B–5. Rozpisujemy je po odbiorze poprzedniej fali (`prompty/06-rozpisanie-fali.md`).
- Gotowego projektu ekranów dalszych fal. Jest komplet 61 plansz, ale ekrany fal 2–5 pokazują kierunek: szczegóły ustala rozpisanie fali i test z zespołem.
- Materiałów marketingowych i kampanii. Są gotowe jako osobne pliki, poza repozytorium systemu.
- Rozliczeń. Ceny i terminy etapów ustalasz z firmą osobno.
