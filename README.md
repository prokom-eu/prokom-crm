# PRO-KOM System (prokom-crm)

Jedna aplikacja dla całej firmy PRO-KOM: klienci, sprawy, oferty, zlecenia, terminy, czas pracy. Strefa Biznes i Strefa Klienta to ta sama aplikacja widziana przez klienta.

**Zaczynasz? Przeczytaj `START-TUTAJ.md`.**

## Stan

Repozytorium zawiera zasady, dokumentację, plan i sprawdzenia. Kod aplikacji powstaje od kroku 0.1 (`docs/14-plan-realizacji.md`).

## Mapa

| Katalog | Co zawiera |
|---|---|
| `docs/` | dokumentacja: źródło prawdy dla kodu (`docs/00-indeks.md`), katalog funkcji (`docs/19-katalog-funkcji.md`), ekrany (`prywatne/ekrany/`) |
| `.claude/` | zasady, polecenia, pomocnicy i blokady Claude Code |
| `backend/` | Django i API (od kroku 0.1) |
| `frontend/` | Next.js: panel i Strefa (od kroku 0.1) |
| `agent/` | program w firmie: czyta Subiekta i SeKaFi (od kroku 0.7) |
| `shared/` | kontrakt API i wspólne przypadki testowe |
| `infra/` | usługi lokalne, reguła gałęzi, ustawienia trybu auto |
| `scripts/` | scalanie PR, pomiar CI, ustawienie repozytorium |
| `prompty/` | gotowe polecenia dla sesji Claude Code |

## Komendy

```bash
make setup        # zależności (raz po sklonowaniu i w każdym nowym worktree)
make dev          # usługi w Dockerze, API :8000, panel :3000
make seed         # zmyślone dane ćwiczebne
make check-fast   # szybka pętla: tylko to, czego dotyczy zmiana
make check        # to samo co CI; przed każdym PR
make e2e          # testy w przeglądarce
make ci-czasy     # ile naprawdę trwa CI i scalanie
node scripts/opracowanie.mjs --brak   # które kroki, etapy i fale nie mają prywatnego opracowania
make ksiega       # cała dokumentacja w jednym pliku (generowany, poza repozytorium)
```

## Zasady w trzech zdaniach

1. Dokumentacja jest źródłem prawdy; zmiana zachowania to zmiana dokumentacji w tym samym PR.
2. Najpierw test, potem kod; każdy PR przechodzi `make check`.
3. PR scala skrypt po zielonych sprawdzeniach; zmiany z listy „stop” czekają na Krystiana (`docs/15-praca-autonomiczna.md`).

## Bezpieczeństwo

Repozytorium jest na początku publiczne (ADR 0011): wszystko, co tu trafi, przeczyta każdy, także po późniejszym ukryciu. Nie trafiają do niego prawdziwe dane klientów, kopie baz, sekrety, adresy serwerów ani wyniki audytów (`docs/09-bezpieczenstwo-rodo.md`).

`make setup` instaluje hooki Gita dla wszystkich gałęzi i worktree tego repozytorium. Zatrzymują commit i wypchnięcie pliku z `prywatne/`, także skopiowanego pod inną nazwą albo usuniętego w późniejszym commicie. Samą ścieżkę sprawdza też `make check-secrets` w CI: na GitHubie nie ma `prywatne/`, więc kopii pod inną nazwą CI nie rozpozna. Hook łapie tylko dokładne kopie: zmienionego pliku ani wklejonego fragmentu nie zauważy.
