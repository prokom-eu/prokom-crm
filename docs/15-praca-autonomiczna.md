# 15. Praca autonomiczna

Krystian zgodził się 27.12.2026, żeby Claude Code samodzielnie tworzył pull requesty, sprawdzał je, naprawiał, scalał, edytował i usuwał własne gałęzie. Krystian sprawdza pracę na końcu fali. Ten dokument mówi, gdzie ta zgoda się kończy. Jest na liście „stop”: zmienia go tylko Krystian.

Zasada: **samodzielnie robisz wszystko, co da się cofnąć jednym `git revert` i co nie wychodzi poza to repozytorium.** Reszta czeka na Krystiana.

## 1. Wolno bez pytania

- Tworzyć gałęzie `krok-<id>-<opis>` i `poprawka-<opis>`, commitować, wypychać.
- Otwierać PR, edytować ich tytuł, opis i etykiety, zamykać własne PR zastąpione nowszymi.
- Naprawiać czerwone sprawdzenia, rozwiązywać konflikty przez `git merge origin/main`.
- Scalać własne PR skryptem `node scripts/pr-merge.mjs <numer>`, gdy klasyfikacja to `auto`, a sprawdzenia są zielone.
- Usuwać własne gałęzie po scaleniu i własne worktree (`git worktree remove`).
- Cofać własny PR, który zepsuł main (`git revert` w nowym PR).
- Dodawać tabele, kolumny z wartością domyślną, indeksy.
- Dopisywać linie do `shared/test-vectors/*.jsonl`.
- Aktualizować dokumenty dziedzinowe, słownik, `16-otwarte-kwestie.md`, `90-pomysly-pozniej.md`, statusy w `14-plan-realizacji.md`, dzienniki i raporty w `docs/odbiory/` i `docs/spikes/`.
- Zakładać i zamykać zgłoszenia (`gh issue`).
- Uruchamiać do 3 budowniczych równolegle w osobnych worktree.

## 2. Stop: PR z etykietą `czeka-na-krystiana`, bez scalania

Zmiana jest dozwolona do przygotowania, ale scala ją dopiero decyzja Krystiana. Listę ścieżek trzyma `infra/github/stop-paths.json`, a pilnuje jej `scripts/pr-merge.mjs`.

| Obszar | Przykłady |
|---|---|
| Zasady pracy i narzędzia | `.github/`, `.claude/settings.json`, `.claude/hooks/`, `infra/github/`, `infra/claude/`, `scripts/pr-merge.mjs`, ten dokument |
| Bezpieczeństwo | `09-bezpieczenstwo-rodo.md`, istniejący kod logowania, sesji, uprawnień i klas danych, ustawienia produkcyjne |
| Pieniądze | istniejące zachowanie `core/domain/money.py` i `apps/offers/domain/pricing.py`; zmiana albo usunięcie linii w `shared/test-vectors/*.jsonl` |
| To, co widzi klient | istniejące publiczne serializery, klocek `portal`, teksty zgód, regulamin, polityka prywatności |
| AI | istniejący kod bramki AI: co wychodzi do dostawcy |
| Czas pracy i płace | klocek `timesheets` po jego powstaniu |
| Dane | od chwili `liveData: true`: usuwanie i zmiana nazw kolumn, zmiana typu, migracje danych |
| Plan | zmiana zakresu, kolejności albo KA kroku; rozpisanie kroków nowej fali |
| Koszty | nowa płatna usługa albo biblioteka z płatną licencją |

Utworzenie nowego pliku w chronionym miejscu jest dozwolone, gdy krok planu tego wymaga (na przykład pierwszy `pricing.py` w kroku 1.13). Chroniona jest zmiana tego, co już działa.

Skrypt patrzy na ścieżki. Ty patrzysz na znaczenie: jeśli zmieniasz regułę liczenia zysku w innym pliku, to też jest „stop”. Nie omijaj listy dzieleniem zmiany ani przenoszeniem kodu.

Co robisz przy „stop”:

1. Otwierasz PR jak zwykle, z pytaniem do Krystiana w opisie: co zmieniasz, dlaczego, jakie są opcje i którą rekomendujesz.
2. `node scripts/pr-merge.mjs <numer>` nadaje etykietę i kończy bez scalania.
3. Dopisujesz pozycję do `16-otwarte-kwestie.md` i bierzesz następny niezależny krok.

Krystian czyta PR, nadaje etykietę `zgoda-krystiana` i wtedy ponowne `node scripts/pr-merge.mjs <numer>` scala PR. Etykiety `zgoda-krystiana` nie nadajesz sam i nie zdejmujesz `czeka-na-krystiana`.

## 3. Nigdy

- Wypychanie do `main`, force-push, `--no-verify`, `--admin`, `git reset --hard`, `git clean -fd`, `rm -rf`.
- Bezpośrednie `gh pr merge` i zatwierdzanie własnych PR.
- Wyłączanie testów, obniżanie progów, usuwanie sprawdzeń z CI.
- Czytanie plików `.env`, sekretów i zmiennych repozytorium.
- Łączenie się z serwerami, wdrażanie, zmiana DNS.
- Łączenie się z prawdziwym Subiektem, SeKaFi, pocztą, KSeF, bankiem, panelami hurtowni.
- Wkładanie prawdziwych danych klientów, pracowników i hurtowni do repozytorium, testów, promptów i zgłoszeń.
- Zmiana ustawień repozytorium na GitHubie: reguł, uprawnień, widoczności, sekretów.
- Instalowanie obcych skilli, hooków i serwerów MCP.
- Wysyłanie czegokolwiek do ludzi spoza repozytorium: maili, wiadomości, zgłoszeń w cudzych repozytoriach.

Większość tych rzeczy blokują `permissions.deny`, hook `guard.mjs` i tryb auto. Jeśli blokada wydaje się błędna, opisz to w `16-otwarte-kwestie.md`. Nie szukaj obejścia.

## 4. Kiedy sesja staje

- Krok wymaga czegoś od człowieka (pole „Człowiek” w planie).
- Dokumentacja jest sprzeczna albo nie rozstrzyga czegoś, co zmienia zachowanie dla użytkownika, a założenia nie da się łatwo cofnąć.
- Dwie próby naprawy tego samego błędu zawiodły.
- Main jest czerwony i nie da się go naprawić ani cofnąć.
- Tryb auto zablokował to samo działanie trzy razy z rzędu.

Stanąć na jednym kroku nie znaczy stanąć w ogóle: weź następny niezależny krok. Gdy nie ma żadnego, zakończ sesję jednym akapitem: co zrobione, co czeka i na co.

## 5. Tryb auto Claude Code

- Sesje budujące działają w trybie auto. Ustawień trybu nie da się włączyć z repozytorium: Krystian wczytuje `infra/claude/tryb-auto.json` do swoich ustawień albo uruchamia sesję z opcją `--settings` (`START-TUTAJ.md`).
- Tryb auto domyślnie blokuje scalenie PR bez akceptacji człowieka. Wpis w `tryb-auto.json` opisuje zgodę Krystiana na scalanie skryptem po zielonych sprawdzeniach.
- `permissions.deny` i `ask` z `.claude/settings.json` obowiązują zawsze, także w trybie auto. Subagenci podlegają tym samym regułom.
- Gdy klasyfikator blokuje działanie zgodne z tym dokumentem, nie powtarzaj go w kółko. Zapisz, co i dlaczego, i idź dalej.

## 6. Jak Krystian sprawdza

| Kiedy | Co |
|---|---|
| w dowolnej chwili | `gh pr list --label czeka-na-krystiana`, `docs/16-otwarte-kwestie.md`, dziennik fali w `docs/odbiory/` |
| po fali | raport z `/odbior`: werdykt, KA z testami, 10 minut klikania, liczby CI, ryzyka |
| raz w tygodniu | `make ci-czasy` i rozliczenie Actions |

Fala jest odebrana, gdy Krystian sam przeszedł ścieżkę z raportu. Do tego czasu następna fala nie rusza.
