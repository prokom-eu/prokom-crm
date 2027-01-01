# 25. Kontrakt: sklep i PRO-KOM System

Jedyna droga między sklepem a CRM. Ten sam plik jest w obu repozytoriach. Zmiana kształtu jest na liście „stop” w obu i zawsze zaczyna się od strony, która **przyjmuje** dane.

## 1. Zasady

1. Dwa strumienie: CRM → sklep to **publikacje** i **polecenia**, sklep → CRM to **zdarzenia**.
2. Każda wiadomość ma stały identyfikator. Druga taka sama nic nie zmienia i dostaje odpowiedź `200` z `"duplicate": true`.
3. Publikacja niesie pełny stan obiektu i numer wersji. Starsza wersja niż zapisana jest pomijana.
4. Nieznane pole w żądaniu daje `400`. Nowe pole najpierw wdraża odbiorca, potem nadawca.
5. Schematy JSON i przykłady są w `shared/crm-contract/v1/`. Obie strony mają test, który przepuszcza wszystkie przykłady. Skrót katalogu jest zapisany w obu repozytoriach, więc rozjazd zatrzymuje CI.
6. **W tym kontrakcie nie ma ceny zakupu, zysku, marży, ceny minimalnej, nazwy ani magazynu hurtowni.** Test po stronie CRM sprawdza każdą wysyłaną wiadomość.

## 2. Podpis

Nagłówki każdego żądania w obie strony:

| Nagłówek | Treść |
|---|---|
| `X-Prokom-Key` | nazwa klucza, np. `crm-2027-1` |
| `X-Prokom-Timestamp` | czas w sekundach UTC |
| `X-Prokom-Message-Id` | UUID wiadomości |
| `X-Prokom-Signature` | HMAC-SHA256 z: metoda, ścieżka, znacznik czasu, identyfikator, SHA-256 treści |

- Różnica czasu powyżej 5 minut: odmowa. Identyfikator już widziany z inną treścią: odmowa i alarm.
- Osobny sekret w każdą stronę. Podczas wymiany działają dwa klucze naraz, przez 24 godziny.
- Porównanie podpisu w stałym czasie. Błąd odczytu klucza oznacza odmowę.
- Dodatkowo Nginx wpuszcza `/api/crm/` tylko z adresu serwera CRM.

## 3. CRM → sklep: publikacje

`PUT /api/crm/v1/publications`, do 200 pozycji w paczce. Odpowiedź mówi osobno o każdej pozycji: `accepted`, `stale`, `rejected` z powodem.

| Typ | Kiedy | Najważniejsze pola |
|---|---|---|
| `product` | zmiana treści albo gotowości | wszystkie pola produktu (przykład w `shared/crm-contract/v1/examples/`), zdjęcia jako podpisane adresy do jednorazowego pobrania |
| `offer` | zmiana ceny lub stanu, a bez zmian co godzinę jako potwierdzenie | `price_gross`, `regular_price_gross`, `vat_rate`, `availability`, `units_hint`, `checked_at`, `confirmed_by_human` |
| `promotion` | zapis lub zmiana promocji | produkty z cenami, `starts_at`, `ends_at`, `label` |
| `bundle`, `discount_code` | zapis | gotowe kwoty rabatów i limity |
| `page` | publikacja wyglądu | lista sekcji, `version` |
| `brand`, `category` | zmiana | nazwa, kolejność, schemat parametrów |
| `legal_document` | nowa wersja | rodzaj, treść, `valid_from` |
| `settings` | zmiana | godzina graniczna, limity świeżości, czy sklep przyjmuje zamówienia, treść paska informacyjnego |

Przykład `offer`:

```json
{
  "type": "offer",
  "product_id": "0197f3a2-5c1e-7d44-9a10-3b1f5b0c7e21",
  "version": 184,
  "price_gross": "2199.00",
  "regular_price_gross": "2499.00",
  "vat_rate": "23",
  "availability": "in_stock",
  "units_hint": null,
  "checked_at": "2027-05-11T08:15:00+02:00",
  "confirmed_by_human": false
}
```

Odpowiedź zawiera `effective_at`: chwilę, od której cena była widoczna. CRM zapisuje ją w swojej historii, dzięki czemu obie strony liczą najniższą cenę z 30 dni z tych samych danych.

## 4. CRM → sklep: polecenia

| Polecenie | Ścieżka | Co robi |
|---|---|---|
| zmień etap | `POST /orders/{id}/stage` | `ordered`, `out_for_delivery`, `delivered`; tylko do przodu, cofnięcie wymaga `reason` i nie pisze do klienta |
| anuluj | `POST /orders/{id}/cancel` | z powodem; opłacone zamówienie anuluje się razem ze zwrotem |
| oddaj pieniądze | `POST /orders/{id}/refunds` | kwota, powód, `requested_by`; sklep sprawdza limit i zleca zwrot operatorowi |
| dołącz dokument | `POST /orders/{id}/documents` | faktura lub korekta w PDF |
| potwierdź przelew | `POST /orders/{id}/bank-transfer` | wpłata zwykłym przelewem rozpoznana w CRM |
| odpowiedz w sprawie | `POST /cases/{id}/updates` | status i treść odpowiedzi dla klienta |
| koszyk od doradcy | `PUT /advisor-carts/{id}` | pozycje z ceną, imię doradcy, ważność; w odpowiedzi link |
| odpowiedz na opinię | `POST /reviews/{id}/reply` | treść odpowiedzi firmy |

Każde polecenie człowieka niesie `requested_by` (imię do dziennika, nie dla klienta).

## 5. Sklep → CRM: zdarzenia

`POST /api/shop/v1/events` po stronie CRM. Wysyła je skrzynka nadawcza (`05` §3 w repozytorium sklepu).

| Zdarzenie | Co CRM z nim robi |
|---|---|
| `order.placed` | zapisuje zamówienie jako czekające na wpłatę |
| `order.paid` | przenosi do „Do handlowca”, przygotowuje wiadomość |
| `order.cancelled_by_customer` | zamyka, jeśli towar nie został jeszcze zamówiony; inaczej sprawa dla człowieka |
| `payment.mismatch` | sprawa: wpłata w innej kwocie |
| `refund.completed`, `refund.failed` | aktualizuje rozliczenie |
| `delivery.confirmed_by_customer` | etap „Dostarczone” |
| `case.opened`, `case.customer_replied` | sprawa z terminem i zdjęciami |
| `inquiry.created` | sprawa „Zapytanie o cenę” z listą produktów |
| `question.asked` | rozmowa przy produkcie |
| `review.submitted` | opinia do sprawdzenia |
| `advisor_cart.opened`, `advisor_cart.paid` | informacja dla doradcy |
| `old_appliance.requested` | zadanie: odbiór starego sprzętu |
| `cart.left_with_consent` | jedna wiadomość za zgodą (fala 4) |
| `search.weekly_report` | czego szukali i nie znaleźli |
| `publication.rejected` | produkt „do uzupełnienia” z powodem |

Przykład `order.paid`:

```json
{
  "event_id": "0197f3b9-1a07-7c55-8f02-6f0b5b6a9d10",
  "type": "order.paid",
  "occurred_at": "2027-05-11T10:42:07+02:00",
  "order": {
    "id": "0197f3b8-77aa-7e10-b3c4-0d9b0a1f2e33",
    "number": "2027/0148",
    "total_gross": "2428.00",
    "payment": {"provider": "p24", "provider_order_id": "312345678", "method": "blik", "confirmed_at": "2027-05-11T10:42:05+02:00"},
    "delivery": {"name": "Anna Przykładowa", "phone": "+48600100200", "street": "Przykładowa 1", "postal_code": "00-001", "city": "Warszawa", "note": "II piętro, winda"},
    "invoice": null,
    "old_appliance_requested": true,
    "delivery_window": {"from": "2027-05-14", "to": "2027-05-18"},
    "lines": [
      {"product_id": "0197f3a2-5c1e-7d44-9a10-3b1f5b0c7e21", "ean": "4242005000000", "brand": "Bosch", "model": "WGG000PL", "quantity": 1, "unit_price_gross": "2199.00", "discount_gross": "0.00", "vat_rate": "23"},
      {"product_id": "0197f3a2-9d10-7a31-8b55-91c0e2f0a412", "ean": "4242002000000", "brand": "Bosch", "model": "TWK000", "quantity": 1, "unit_price_gross": "229.00", "discount_gross": "0.00", "vat_rate": "23"}
    ]
  }
}
```

## 6. Pytanie na żywo

`POST /api/shop/v1/offer-check` w CRM: lista produktów, odpowiedź z ceną i dostępnością. Limit 2 sekund. Wołane tylko przed rejestracją płatności. Brak odpowiedzi: patrz `07` §8 w repozytorium sklepu.

## 7. Awarie

| Co się dzieje | Skutek |
|---|---|
| CRM nie odpowiada | zdarzenia czekają i ponawiają się; alarm po 30 minutach |
| sklep nie odpowiada | publikacje czekają w CRM; przy powrocie idzie tylko najnowsza wersja każdego obiektu |
| CRM wycofał wersję z kopii | numery wersji mogą się cofnąć: polecenie `resync` z nowym `epoch` zastępuje wszystko |
| odrzucony podpis | `401`, licznik prób, alarm po 5 w ciągu 10 minut |
| odrzucona treść | `400` z listą pól; wiadomość zostaje w CRM jako błąd kontraktu |

## 8. Porównanie nocne

O 2:30 sklep pobiera z CRM listę: produkt, wersja oferty, cena, dostępność oraz zamówienia z 7 dni z etapem i sumą wpłat. Rozjazdy:

- cena lub wersja: pełna publikacja tego produktu,
- zamówienie opłacone w sklepie, a nieznane w CRM: ponowne wysłanie i alarm,
- zamówienie znane CRM, a nieznane w sklepie: alarm, nic nie poprawiamy sami.

Wynik widać w CRM na ekranie „Czy sklep działa”.

## 9. Atrapy

`FakeCrm` w sklepie i `FakeStorefront` w CRM powstają z tych samych przykładów w `shared/crm-contract/v1/examples/`. Dzięki temu oba projekty można budować osobno.
