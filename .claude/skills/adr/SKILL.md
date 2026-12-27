---
name: adr
description: "Tworzy zapis decyzji architektonicznej (ADR) w docs/adr i dopisuje go do indeksu. Użyj, gdy wybierasz między rozwiązaniami w sposób, który trudno potem cofnąć."
argument-hint: "[tytuł decyzji]"
---

Utwórz ADR dla decyzji: **$ARGUMENTS**

1. Znajdź najwyższy numer w `docs/adr/` i nadaj kolejny (4 cyfry).
2. Plik `docs/adr/NNNN-krotki-slug.md`:
   ```
   # ADR NNNN: Tytuł
   **Status:** proponowana · **Data:** RRRR-MM-DD
   ## Kontekst
   ## Decyzja
   ## Konsekwencje   (zalety, koszty i ryzyka)
   ## Alternatywy odrzucone   (każda z powodem)
   ## Jak sprawdzimy, że decyzja była dobra
   ```
3. Pisz krótko i konkretnie: liczby, nazwy, linki do źródeł. Bez ogólników.
4. Dopisz ADR do tabeli w `docs/00-indeks.md`.
5. Jeśli ADR zastępuje wcześniejszy, zmień status starego na „zastąpiona przez NNNN”.
6. Status „obowiązuje” nadaje Krystian. ADR o nowej zależności płatnej, zmianie technologii, modelu uprawnień albo danych osobowych idzie w PR z etykietą `czeka-na-krystiana`.
