# ADR 0006: Scalanie bez wymogu aktualnej gałęzi, pełne sprawdzenie na main, liniowe migracje

**Status:** obowiązuje · **Data:** 2026-12-27 · **Decyzja:** Krystian Potaczek

## Kontekst

Kilka sesji Claude Code pracuje równolegle. Wymóg „gałąź aktualna z main” sprawia, że każde scalenie unieważnia pozostałe PR i wymusza kolejny bieg. Kolejka scalania GitHuba rozwiązuje to dokładnie, ale w repozytorium prywatnym wymaga planu Enterprise.

## Decyzja

Reguła gałęzi main wymaga czterech sprawdzeń, bez wymogu aktualnej gałęzi. Scalanie tylko przez squash. Po każdym scaleniu biegnie komplet sprawdzeń na main. Czerwony main ma pierwszeństwo przed każdą inną pracą. Migracje są liniowe w klocku (`max_migration.txt`), a kontrakt API jest w jednym pliku, więc kolizje wychodzą jako konflikt w Git. Do liniowych migracji używamy pakietu django-linear-migrations; krok 0.1 potwierdził zgodność wersji 2.19 z Django 5.2 i Pythonem 3.14 (`backend/tests/architecture/test_linear_migrations.py`).

## Konsekwencje

- PR scala się, gdy tylko jego sprawdzenia są zielone.
- Dwa PR zielone osobno mogą zepsuć main razem; wykrywa to bieg po scaleniu, a naprawą jest poprawka albo cofnięcie.
- Bez planu z regułami gałęzi wymagań pilnują tylko skrypt i hook.

## Alternatywy odrzucone

- Wymóg aktualnej gałęzi: bezpieczny, ale przy pracy równoległej mnoży biegi.
- Kolejka scalania: najlepsza technicznie, niedostępna w tym planie.
- Jedna sesja naraz: bezpiecznie i wolno.

## Jak sprawdzimy, że decyzja była dobra

Liczba czerwonych biegów na main w tygodniu. Jeśli częściej niż raz, wracamy do tematu kolejki scalania albo ograniczamy równoległość.
