# ADR 0019: E-sklep to klocek w CRM, strona sklepu to osobna aplikacja

**Status:** propozycja · **Data:** 2027-01-01 · **Decyzja:** Krystian Potaczek

## Kontekst

Firma buduje własny sklep internetowy z AGD i RTV. Obsługuje go ta sama osoba, która pracuje w CRM. Ceny zakupu są poufne, a sklep jest otwarty dla całego internetu.

## Decyzja

1. Zarządzanie sklepem jest klockiem `apps/eshop` w tym systemie. Sklep nie ma własnego panelu pracownika.
2. Strona dla klientów jest osobną aplikacją w repozytorium `prokom-sklep`, na osobnym serwerze.
3. Łączy je jeden kontrakt: `docs/25-kontrakt-sklep.md` i `shared/crm-contract/`, identyczny w obu repozytoriach. Nie ma w nim zakupu, zysku, ceny minimalnej, hurtowni ani magazynu.
4. Zamówienia z Allegro idą tą samą drogą, więc pierwszy etap działa przed startem sklepu.

## Konsekwencje

- Jeden ekran pracy, jedna karta klienta, jedne uprawnienia.
- Awaria CRM nie zatrzymuje sprzedaży, a włamanie do sklepu nie ujawnia zysku.
- Zmiana kontraktu dotyczy dwóch repozytoriów i zawsze zaczyna się od strony, która przyjmuje dane.

## Alternatywy odrzucone

- Sklep wewnątrz CRM: otwarty internet w systemie z danymi firmy.
- Panel w sklepie: drugie miejsce pracy, drugie konta, ceny zakupu na serwerze sklepu.

## Jak sprawdzimy, że decyzja była dobra

CRM wyłączony na godzinę nie gubi i nie dubluje żadnego zamówienia. Test zakazanych nazw przechodzi na każdej wiadomości.
