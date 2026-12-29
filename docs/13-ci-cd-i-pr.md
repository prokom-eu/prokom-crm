# 13. CI, pull requesty i scalanie

Cel: PR sprawdzony w kilka minut i scalony bez udziału człowieka, przy main, który zawsze działa. Liczby, z których wynikają decyzje, są w `prywatne/analiza-warsztatu-2026-12-27.md`.

## 1. Skąd te decyzje

| Co zmierzyliśmy w poprzednich repozytoriach | Co z tego wynika tutaj |
|---|---|
| sprawdzenie PR z testami w przeglądarce: mediana 13,4 min, 10% biegów ponad 33 min | testy w przeglądarce poza PR |
| 44% biegów PR nie kończyło się na zielono; w zbadanych porażkach zawodziły testy w przeglądarce i przygotowanie bazy do nich | PR sprawdza tylko to, co szybkie i deterministyczne |
| bez testów w przeglądarce (aplikacja ofert): mediana 1,1 min | cel 5 minut jest realny |
| od otwarcia PR do scalenia: mediana 20 min, 10% ponad 5,7 godziny; scalał człowiek | scala automat po zielonych sprawdzeniach |
| wymóg „gałąź aktualna z main” przy pracy równoległej wymusza powtórne biegi | bez tego wymogu; w zamian pełne sprawdzenie po scaleniu |

## 2. Sprawdzenia PR

Sześć wymaganych sprawdzeń o stałych nazwach (`infra/github/ruleset-main.json`). Pierwsze cztery są w `.github/workflows/ci.yml`:

| Sprawdzenie | Co robi | Cel `make` |
|---|---|---|
| `backend` | program w firmie (`check-agent`: ruff, mypy, testy z pokryciem) i backend: ruff, mypy, import-linter, migracje, szybkie testy z pokryciem, ładowanie ustawień produkcyjnych | `check-backend` |
| `frontend` | typy z kontraktu, eslint, format, TypeScript, Vitest z pokryciem, build | `check-frontend` |
| `api-contract` | `shared/openapi.yaml` odpowiada backendowi | `check-api-contract` |
| `secrets` | brak kluczy, haseł i tokenów | `check-secrets` |
| `zgoda` | zwykły PR przechodzi sam; PR z listy „stop” albo z etykietą `czeka-na-krystiana` jest czerwony, dopóki nie ma `zgoda-krystiana` | nie ma, biegnie tylko na GitHubie (`zgoda.yml`) |
| `CodeQL` | analiza kodu GitHuba: czerwona przy nowym alercie o wysokiej wadze | nie ma, biegnie tylko na GitHubie |

Zasady:

- CI woła te same cele co `make check`. Jeśli coś przechodzi lokalnie, a nie w CI, to błąd konfiguracji do naprawienia, a nie do obejścia.
- Każdy job sam sprawdza, czy PR dotyka jego obszaru (`scripts/zmiany.mjs`). PR tylko z dokumentacją kończy się w kilkanaście sekund. Przy błędzie wykrywania job sprawdza wszystko.
- Nie używamy filtra ścieżek na poziomie workflow: pominięty workflow zostawia wymagane sprawdzenie w stanie „oczekuje” i PR nigdy się nie scali.
- Nowszy commit w PR przerywa starszy bieg.
- Testy `slow` i testy w przeglądarce tu nie biegną.
- `zgoda` bierze skrypt i listę „stop” z `main`, a nie z PR, więc PR nie może sam sobie dać zgody. Czerwona `zgoda` z komunikatem „Ten PR czeka na etykietę” to oczekiwanie na decyzję, nie błąd do naprawienia. Działa także przy automatycznym scalaniu włączonym na stronie GitHuba.
- Fałszywy alert CodeQL zamyka Krystian na GitHubie z podaniem powodu. Przed przejściem na prywatne repozytorium `CodeQL` trzeba zdjąć z wymaganych razem z wprowadzeniem zamiennika (`21-bezpieczenstwo-od-startu.md` §5), bo inaczej każdy PR będzie czekał bez końca.
- `zgoda` działa na zdarzeniu `pull_request_target`, które GitHub od 2.12.2026 domyślnie blokuje w publicznych repozytoriach (bieg kończy się `startup_failure`). Dopuszcza ją polityka Actions ograniczona do jednego pliku: Settings → Actions → Policies, workflow `.github/workflows/zgoda.yml`, dozwolone zdarzenie `pull_request_target`. Zakłada ją Krystian. Wyjątek jest bezpieczny, dopóki ten workflow nie pobiera ani nie uruchamia kodu z PR. Opis: [Securely using pull_request_target](https://gh.io/securely-using-pull_request_target).
- Zmianę `infra/github/ruleset-main.json` włącza na GitHubie Krystian po scaleniu: `node scripts/ustaw-repo.mjs --regula --tak`. Nowe sprawdzenie musi najpierw istnieć na `main` i zakończyć się wynikiem w jakimś PR, inaczej każdy PR utknie. PR otwarty wcześniej dostanie je dopiero po nowym commicie albo zmianie etykiety.

## 3. Scalanie

1. Skill `/pr` uruchamia `node scripts/pr-merge.mjs --classify`. Lista obejmuje też progi pokrycia: w `Makefile`, `backend/pyproject.toml` i `frontend/package.json` tylko wiersze z progiem. Wynik `stop` oznacza etykietę `czeka-na-krystiana` i brak scalenia (`15-praca-autonomiczna.md`).
2. Dla wyniku `auto` skrypt `node scripts/pr-merge.mjs <numer>`:
   - gdy repozytorium ma regułę gałęzi z wymaganymi sprawdzeniami: włącza automatyczne scalenie (squash, usunięcie gałęzi) i kończy. GitHub scala PR sam, gdy sprawdzenia przejdą. Sesja nie czeka.
   - gdy reguły nie ma: sam czeka na wynik sprawdzeń i scala dopiero po zielonym. Bez tego polecenie z opcją automatycznego scalenia scaliłoby PR od razu.
3. Tylko squash. Historia main jest liniowa: jeden commit na PR, z tytułem PR.
4. Hook `guard.mjs` blokuje bezpośrednie `gh pr merge`. PR scala wyłącznie skrypt, żeby lista „stop” nie dała się ominąć przez pomyłkę.

### Dlaczego bez wymogu „gałąź aktualna z main”

Przy trzech sesjach pracujących naraz każdy scalony PR unieważniałby pozostałe i wymuszał kolejny pełny bieg. Zamiast tego:

- konflikt w plikach wykryje Git (PR przestaje być scalalny),
- konflikt migracji wykryje `max_migration.txt` (dwie migracje tego samego klocka zawsze dają konflikt w Git),
- konflikt kontraktu API wykryje `shared/openapi.yaml`,
- konflikt znaczeniowy (dwa PR zielone osobno, czerwone razem) wykryje pełny bieg po scaleniu.

Kolejka scalania GitHuba rozwiązuje ten sam problem dokładniej, ale w repozytorium prywatnym wymaga planu Enterprise. Uzasadnienie: ADR 0006.

## 4. Po scaleniu: main

Plik `.github/workflows/main.yml`. Po każdym scaleniu biegnie komplet bez pomijania obszarów: `make check`, testy `slow` i testy w przeglądarce.

- Gdy scaleń jest kilka pod rząd, starszy bieg jest przerywany i sprawdzany jest najnowszy stan.
- Czerwony wynik zakłada zgłoszenie z etykietą `main-czerwony`. Zielony je zamyka.
- **Czerwony main ma pierwszeństwo przed każdą inną pracą.** Skill `/napraw-ci main`: mała oczywista poprawka albo cofnięcie ostatniego PR (`git revert`), a naprawa na spokojnie w nowym PR.
- Dopóki main jest czerwony, żadna sesja nie scala nowych PR poza naprawą.

## 5. W nocy i co tydzień

- `nightly.yml`: podatności w zależnościach Pythona i JavaScriptu. Wynik czerwony zakłada zgłoszenie.
- Dependabot: raz w tygodniu, w grupach. Aktualizacje główne Django i Next.js są pomijane: to zaplanowana praca z czytaniem informacji o wydaniu. PR Dependabota przechodzą te same sprawdzenia i scala je sesja prowadząca przez `/pr`.

## 6. Plan GitHuba: decyzja Krystiana

Na początku repozytorium jest publiczne (opcja C, ADR 0011). Przed próbami na kopii Subiekta przechodzi na prywatne i wtedy wybieramy A albo B.

| Opcja | Co daje | Czego nie daje | Koszt |
|---|---|---|---|
| A. Prywatne w `prokom-eu`, plan Team | reguła gałęzi wymuszana przez GitHuba, automatyczne scalanie po stronie GitHuba, 18 USD mocy obliczeniowej Actions miesięcznie w cenie | kolejki scalania | opłata za każde konto w organizacji według [cennika GitHuba](https://github.com/pricing) |
| B. Prywatne w `prokom-eu`, plan Free | wszystko działa przez skrypt, 12 USD mocy Actions miesięcznie w cenie | GitHub niczego nie wymusza: reguł pilnują tylko skrypt i hook; sesja czeka na wynik sprawdzeń | bez opłaty za plan |
| C. Publiczne | reguły, automatyczne scalanie i nielimitowane Actions za darmo | ochrony kodu i historii: każdy je czyta. Tylko na początek, bez dokumentów wewnętrznych i prawdziwych danych | nie dotyczy |

Rekomendacja: A, jeśli organizacja ma mało kont. B jest uczciwym startem i można przejść na A bez zmian w kodzie: wystarczy uruchomić `node scripts/ustaw-repo.mjs --tak`.

Źródła: [plany GitHuba](https://docs.github.com/en/get-started/learning-about-github/githubs-plans), [reguły gałęzi](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets), [kolejka scalania](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue).

Gdzie stoi repozytorium, wiąże się z nieustaloną sprawą praw do kodu i utrzymania (`16-otwarte-kwestie.md`). Warto ją spisać przed pierwszym commitem.

### Koszt Actions w repozytorium prywatnym

W repozytorium publicznym Actions są bezpłatne, dlatego poprzedni projekt nie miał tego kosztu. W prywatnym każda minuta się liczy:

- standardowy runner Linux kosztuje 0,006 USD za minutę, a czas każdego joba jest zaokrąglany w górę do pełnej minuty ([cennik runnerów](https://docs.github.com/en/billing/reference/actions-runner-pricing)),
- kwota w cenie planu (12 albo 18 USD) to około 2000 albo 3000 minut.

Szacunek dla tego projektu, do sprawdzenia po pierwszym tygodniu: PR z czterema jobami to około 6–8 minut rozliczeniowych, bieg po scaleniu około 14. Przy 20 scalonych PR dziennie daje to rząd 10 000 minut miesięcznie, czyli około 60 USD, z czego 12–18 USD pokrywa plan. To założenie, nie pomiar.

Jak trzymamy koszt w ryzach:

- joby pomijają pracę, gdy PR nie dotyka ich obszaru,
- bieg po scaleniu sprawdza tylko najnowszy stan, a nie każdy commit,
- małe PR zamiast wielu poprawek w jednym: mniej powtórnych biegów,
- `make ci-czasy` pokazuje czasy; raz w tygodniu warto zajrzeć w rozliczenie Actions w ustawieniach organizacji,
- limit wydatków na Actions ustawia właściciel organizacji. Po jego wyczerpaniu sprawdzenia przestają biec, więc ustaw go z zapasem albo świadomie.

## 7. Liczby, które śledzimy

`make ci-czasy` (skrypt `scripts/ci-czasy.mjs`) liczy z danych GitHuba:

| Miara | Cel |
|---|---|
| mediana czasu sprawdzenia PR | do 5 min |
| 90% biegów PR | do 8 min |
| PR zielone za pierwszym razem | co najmniej 85% |
| czerwone biegi na main | zero w tygodniu |
| od otwarcia PR do scalenia, mediana | do 10 min |

Raport odbioru fali zawiera te liczby. Gdy mediana przekracza cel, następny PR to przyspieszenie, a nie funkcja.

## 8. Wdrożenie

Serwer: obecny VPS firmy (ADR 0010). Obrazy buduje GitHub Actions po scaleniu do `main`, a wdrożenie uruchamia Krystian skryptem na serwerze (`20-wdrozenie-vps.md`, krok 0.15). Claude Code nie łączy się z serwerem. Każda zmiana w `.github/` i `infra/vps/` jest na liście „stop”.
