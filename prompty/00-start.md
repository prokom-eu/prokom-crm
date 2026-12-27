# Pierwsza sesja w repozytorium

Wklej w Claude Code uruchomionym w katalogu repozytorium. Warunek: wykonane kroki z `START-TUTAJ.md`.

```
Zaczynamy budowę PRO-KOM System. Pracujesz samodzielnie w granicach docs/15-praca-autonomiczna.md.

1. Przeczytaj CLAUDE.md, docs/00-indeks.md, docs/14-plan-realizacji.md (fala 0), docs/15-praca-autonomiczna.md, docs/13-ci-cd-i-pr.md, docs/09-bezpieczenstwo-rodo.md i docs/21-bezpieczenstwo-od-startu.md.
2. Sprawdź środowisko i powiedz, czego brakuje: git, gh (zalogowany, z dostępem do tego repozytorium), node, uv, pnpm, docker, make. Sprawdź `gh api repos/{owner}/{repo}/rules/branches/main`, żeby wiedzieć, czy repozytorium wymaga sprawdzeń.
3. Przeczytaj ADR 0001–0012. Jeśli któryś jest sprzeczny z tym, co widzisz w dokumentacji albo w narzędziach, zapisz to w docs/16-otwarte-kwestie.md i idź dalej.
4. Zrealizuj krok 0.1 skillem /krok 0.1. To jedyny krok, w którym zmieniasz całe repozytorium naraz.
5. Zakończ jednym akapitem: co powstało, numery PR, czas biegu CI z `make ci-czasy`, co czeka na mnie.

Bezpieczeństwo jest częścią każdego kroku, nie osobnym etapem: zabezpieczenie powstaje razem z funkcją i ma test, który próbuje je obejść.

Nie zaczynaj kroku 0.2, dopóki main nie jest zielony po kroku 0.1.
```
