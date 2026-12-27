---
paths:
  - "backend/**/migrations/**"
  - "backend/**/models.py"
---

# Reguły migracji

- Jedna zmiana modelu = jedna mała migracja z opisową nazwą (`0007_offer_add_valid_until`). Bez migracji „squash” w trakcie fali.
- Migracje są liniowe w obrębie klocka. Plik `max_migration.txt` w katalogu migracji wskazuje ostatnią. Dwa PR z migracją tego samego klocka dadzą konflikt w Git, i o to chodzi: rozwiąż go przez `git merge origin/main`, przenumeruj swoją migrację i uruchom testy.
- Dozwolone samodzielnie: nowa tabela, nowa kolumna z wartością domyślną lub `null=True`, nowy indeks tworzony współbieżnie, nowa wartość enumu.
- Lista „stop” (etykieta `czeka-na-krystiana`, bez scalania): usunięcie lub zmiana nazwy kolumny albo tabeli, zmiana typu kolumny, migracja danych na istniejących rekordach, zmiana ograniczeń, które mogą odrzucić istniejące dane.
- Zmiana wsteczna w dwóch krokach: najpierw kod, który działa ze starym i nowym schematem, potem osobny PR sprzątający.
- Migracja danych osobno od migracji schematu, z funkcją odwrotną albo jawnym `RunPython.noop` i komentarzem `why:`.
- Nie edytuj migracji, która jest już na main.
- `make check` uruchamia `makemigrations --check --dry-run`. Brakująca migracja to błąd, nie ostrzeżenie.
