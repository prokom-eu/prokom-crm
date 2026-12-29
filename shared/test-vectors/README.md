# Wspólne przypadki testowe

Pliki w tym katalogu to jedno źródło prawdy dla reguł, które łatwo zepsuć po cichu. Każda linia pliku `.jsonl` to jeden przypadek.

| Plik | Co sprawdza | Kto czyta |
|---|---|---|
| `money-totals.jsonl` | sumy netto, VAT i brutto dla obu sposobów liczenia | testy `apps/offers/domain/pricing.py` |
| `money-profit.jsonl` | zysk, marża, narzut | testy `apps/offers/domain/pricing.py` |
| `money-price-from-cost.jsonl` | cena sprzedaży z ceny zakupu i narzutu albo marży | testy `apps/offers/domain/pricing.py` |
| `workdays-business-days.jsonl` | dodawanie dni roboczych z pominięciem świąt | testy `core/calendar` |
| `workdays-working-minutes.jsonl` | dodawanie minut pracy firmy | testy `core/calendar` |
| `commands.jsonl` | rozpoznawanie zdań z paska u góry (`docs/22-pasek.md`); nazwy firm są zmyślone, poniedziałek 28.12.2026 | testy `core/command` (krok 1.10) |
| `holidays-2027.json` | święta ustawowe w 2027 roku | porównanie z biblioteką świąt |
| `bridge-batch.json` | paczka z programu w firmie i limity, na które umówiły się obie strony (`docs/08` §2); dane są zmyślone | testy `agent/` i `apps/bridge` |

Zasady pieniędzy w tych plikach (`docs/07-oferty.md` §3):

- `Decimal`, dwa miejsca, zaokrąglenie połówki w górę (`ROUND_HALF_UP`).
- VAT liczony sumarycznie według stawek.
- Sposób `NET`: VAT od sumy netto. Sposób `GROSS`: VAT wyliczany z sumy brutto.
- Wartości pieniężne są napisami z dwoma miejscami po kropce. Nie zamieniaj ich na liczby zmiennoprzecinkowe.

Zasady pracy z plikami:

- Nową regułę albo znaleziony błąd **dopisujesz jako nową linię** na końcu właściwego pliku. Test domeny czyta cały plik (`parametrize`). Dopisanie linii jest dozwolone bez pytania.
- **Zmiana albo usunięcie istniejącej linii jest na liście „stop”** (`docs/15-praca-autonomiczna.md`), bo zmienia sposób liczenia pieniędzy albo terminów. Pilnuje tego `scripts/pr-merge.mjs`.
- Godziny pracy w `workdays-working-minutes.jsonl` (poniedziałek–piątek 9:00–17:00) to założenie testowe, a nie ustalenie firmy. Prawdziwe godziny są ustawieniem.
- Dni wolne: soboty, niedziele i święta ustawowe w Polsce, od 2025 roku także 24 grudnia.
