---
name: przeglad
description: "Niezależny przegląd bieżących zmian (diff względem main) według standardów projektu i kryteriów akceptacji kroku."
argument-hint: "[opcjonalnie id-kroku]"
---

Przeprowadź przegląd bieżących zmian. Krok (jeśli podany): $ARGUMENTS

1. Zbierz diff: `git diff origin/main...HEAD` oraz niezacommitowane zmiany.
2. Jeśli podano krok, odczytaj jego KA z `docs/14-plan-realizacji.md`.
3. Uruchom subagenta `code-reviewer` z listą zmienionych plików, id kroku i KA. Dla zmian w obszarze klienta, uprawnień, logowania i danych osobowych uruchom też `security-reviewer`.
4. Uruchom `make check` i dołącz wynik.
5. Wynik w trzech grupach:
   - **Do poprawy przed scaleniem**: poprawność, wymagania, bezpieczeństwo danych, łamanie architektury, brak testu dla KA,
   - **Warto poprawić**: czytelność, nazwy, uproszczenia,
   - **Opcjonalne**: preferencje.
   Każda uwaga: plik:linia, problem, propozycja.
6. Poprawki z pierwszej grupy wprowadź od razu. Pozostałe wypisz w opisie PR.
