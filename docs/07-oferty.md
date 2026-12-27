# 07. Katalog, Cennik usług, Oferty

Druga część fali 1A. Cel: żadna oferta nie powstaje poza systemem. Moduł projektujemy z prawdziwych ofert z listopada i grudnia 2026, a nie z teorii.

## 1. Co musi umieć

| Co widać w dotychczasowych ofertach | Co robi system |
|---|---|
| ten sam numer u dwóch klientów | numer nadaje baza przy zapisie, bez powtórzeń |
| ten sam sprzęt dla dwóch urzędów | „Kopiuj dla innego klienta” |
| raz kontakt szefa, raz Krystiana | wystawca do wyboru, domyślny dla linii |
| usuwanie sekcji: warunki, jak zamówić | bloki szablonu włączane i wyłączane |
| ceny raz netto, raz brutto | wpisujesz dowolną, druga liczy się sama |
| kilka modeli do wyboru, bez sumy | dwa układy: zestaw z sumą i porównanie wariantów |
| zdjęcia i parametry szukane za każdym razem | katalog zapamiętuje produkt po pierwszym użyciu |
| narzut liczony ręcznie | zakup, narzut, marża i zysk liczone przez system, widoczne tylko dla zespołu |
| zapytania do producentów i terminy dostaw | hurtownia, ważność ceny zakupu, notatka wewnętrzna przy pozycji |
| mail do klienta pisany osobno | treść maila z szablonu |

## 2. Katalog i Cennik usług (`apps/catalog`)

- **Produkt**: nazwa, EAN, symbol producenta, marka, kategoria, parametry, zdjęcie, stawka VAT. Powstaje przy pierwszym użyciu w ofercie albo z importu.
- **Katalog startowy** pochodzi z prokombiznes.pl (464 pozycje ze zdjęciami i parametrami). Import jednorazowy z pliku przygotowanego przez Krystiana (`16-otwarte-kwestie.md`).
- **Cena zakupu** ma zawsze datę i źródło. Nie nadpisujemy: nowa cena to nowy wpis. W ofercie widać, z kiedy jest cena, i ostrzeżenie, gdy jest starsza niż próg z ustawień.
- **Cennik usług**: montaż, konfiguracja, dojazd, godzina pracy, fiskalizacja, szkolenie. Każda pozycja ma cenę netto, koszt firmy, przewidywany czas i linię. Stawki ustawia właściciel systemu w Ustawieniach; do tego czasu dane startowe są oznaczone „do ustalenia”.
- **Zestaw** łączy towar z pracą: „telefon z ochroną”, „laptop do biura”, „kasa na start”.
- EAN normalizujemy do GTIN-13 z cyfrą kontrolną. EAN nie jest unikalnym kluczem.

## 3. Pieniądze w ofercie (`apps/offers/domain/pricing.py`)

Liczy tylko serwer. Wszystkie przypadki są w `shared/test-vectors/money-*.jsonl`. Pokrycie tego pliku testami: 100% gałęzi.

### Pozycja

Dane wejściowe: ilość (do 3 miejsc), stawka VAT, cena jednostkowa wpisana jako netto albo brutto, rabat w procentach, cena zakupu netto za sztukę (może jej nie być).

1. Cena po rabacie: `cena × (1 − rabat/100)`, zaokrąglona do grosza.
2. Wartość pozycji: `cena po rabacie × ilość`, zaokrąglona do grosza.

### Sumy: dwa sposoby liczenia

Oferta ma jeden sposób liczenia. Domyślnie: od netto dla firm i instytucji, od brutto dla osób prywatnych i szybkiej oferty przy ladzie.

| Sposób | Jak | Kiedy |
|---|---|---|
| od netto (`NET`) | dla każdej stawki: suma netto pozycji, VAT = suma netto × stawka, brutto = netto + VAT | firmy, instytucje |
| od brutto (`GROSS`) | dla każdej stawki: suma brutto pozycji, VAT = suma brutto × stawka / (1 + stawka), netto = brutto − VAT | osoby prywatne, lada |

Pozycja wpisana w drugiej postaci jest przeliczana na postać oferty za sztukę: brutto na netto przez dzielenie przez `1 + stawka`, netto na brutto przez mnożenie.

Przykład, po co są dwa sposoby: 3 sztuki po 99,99 zł brutto to 299,97 zł. W ofercie liczonej od netto wyjdzie 299,96 zł, bo cena netto za sztukę zaokrągla się do 81,29 zł. Klient przy ladzie ma zobaczyć 299,97 zł.

Do potwierdzenia w próbie Sfery (krok 0.9): sposób liczenia dokumentów w Subiekcie musi dawać te same kwoty co oferta.

### Zysk, marża, narzut

- Zysk pozycji = wartość netto pozycji − `zakup netto × ilość`. Dla usługi kosztem jest koszt firmy z cennika.
- Zysk oferty = suma zysków pozycji.
- **Marża** = zysk / sprzedaż netto. **Narzut** = zysk / zakup netto. Na ekranie zawsze z nazwą.
- Cena z zakupu: narzut `m` daje `zakup × (1 + m/100)`, marża `m` daje `zakup / (1 − m/100)`. Zakup 100 zł: narzut 10% to 110,00 zł, marża 10% to 111,11 zł.
- Pozycja towarowa bez ceny zakupu ma zysk nieznany. Oferta pokazuje wtedy „zysk niepełny” i liczbę takich pozycji. Marża do progu zgody liczy się z pozycji, które mają koszt.
- Zysk pokazujemy netto. To odejście od panelu telefonów, gdzie był brutto (`16-otwarte-kwestie.md`).

### Zgoda na ofertę

Oferta wymaga zgody przed wysłaniem, gdy zachodzi którykolwiek warunek:

| Warunek | Ustawienie |
|---|---|
| marża oferty poniżej progu | `offers.min_margin_percent` |
| wartość netto powyżej progu | `offers.max_value_without_approval` |
| rabat pozycji powyżej progu | `offers.max_discount_percent` |
| pozycja towarowa bez ceny zakupu | zawsze (potwierdzenie „wiem, że brak ceny zakupu”) |

Wartości progów ustawia właściciel systemu w Ustawieniach (`16-otwarte-kwestie.md`). Do tego czasu dane startowe mają progi oznaczone „do ustalenia”, a system wymaga ich ustawienia przed pierwszą prawdziwą ofertą. Oferta wystawiona przez właściciela systemu nie czeka na zgodę, ale zdarzenie zapisuje, że próg był przekroczony. Zgodę daje się z telefonu jednym kliknięciem, z uwagą albo bez.

## 4. Oferta, wersje, stany (`apps/offers`)

```
szkic ──(wymaga zgody)──▶ czeka na zgodę ──zgoda──▶ gotowa ──▶ wysłana ──▶ zaakceptowana
  ▲                            │ odmowa                  │           ├──▶ odrzucona
  └────────────────────────────┘                         │           └──▶ wygasła
  ▲                                                      │
  └──────────── nowa wersja (zmiana po wysłaniu) ◀───────┘
```

- Wersja wysłana jest zamrożona razem z sumami i plikiem PDF. Zmiana tworzy nową wersję w stanie „szkic”, a stara zostaje w historii.
- Numer należy do oferty, nie do wersji. Wzór numeru jest ustawieniem; propozycja: `BIZ/2027/01/014`, licznik osobny dla linii i miesiąca (`16-otwarte-kwestie.md`).
- Ważność: propozycja startowa to 14 dni, a dla telefonów i szybkiej oferty 7 dni. Wartości są w ustawieniach. Po terminie oferta przechodzi w „wygasła” zadaniem okresowym.
- Akceptację w fali 1A zaznacza człowiek („Klient bierze”). Akceptacja z linku wchodzi w fali 2.
- Zaakceptowana oferta oznacza sprawę jako wygraną i zapisuje zdarzenie `offer.accepted`. Zlecenie powstanie z niego w fali 3.
- Dwie osoby nie edytują tej samej wersji naraz: zapis wymaga zgodnego `version`, a ekran mówi, kto zmienił ofertę przed chwilą.
- Pole „tańsze wyjście”: jedno zdanie, gdy klientowi wystarczy naprawa albo rozbudowa. Widoczne na ofercie dla klienta, jeśli wystawca je włączy.

### Układy

| Układ | Co pokazuje |
|---|---|
| zestaw z sumą | pozycje jednego rozwiązania i suma |
| porównanie wariantów | do trzech wariantów obok siebie, każdy ze swoją sumą; bez sumy łącznej |

### Bloki szablonu

Wstęp, pozycje, podsumowanie, warunki (termin, płatność, dostawa), jak zamówić, dane zamawiającego, kontakt do wystawcy. Każdy poza pozycjami da się wyłączyć. Barwy linii wybierają się same.

## 5. PDF i treść maila

- PDF powstaje z HTML (WeasyPrint) w zadaniu w tle. Szablon korzysta z tokenów marki (`17-gran-ui.md`). Port `PdfRenderer`, w testach atrapa.
- Dane do PDF pochodzą z publicznego serializera. Test sprawdza tekst gotowego PDF: nie ma w nim ceny zakupu, zysku, marży, narzutu, hurtowni ani notatek.
- Kod QR na wydruku prowadzi do podglądu oferty pod losowym tokenem z terminem ważności. W fali 1A to tylko podgląd, bez przycisku „Akceptuję”.
- Treść maila do klienta powstaje z szablonu linii. W fali 1A wystawca kopiuje ją albo wysyła ofertę z jednej skrzynki systemowej (port `Mailer`), jeśli Krystian ją skonfiguruje. Wysłanie zawsze wymaga kliknięcia człowieka. Pełna poczta wchodzi w fali 2.

## 6. Szybka oferta przy ladzie

Klient stoi w sklepie, a po około dwóch minutach ma ofertę na papierze albo w mailu. Jeden ekran, bez przechodzenia między zakładkami, na komputerze, tablecie i telefonie. To ten sam moduł co pełna oferta: numer, zysk, zgody i statystyki są wspólne.

1. **Produkt**: nazwa, model albo skan kodu kreskowego. Szukanie w katalogu. Brakujący produkt wpisuje się ręcznie.
2. **Cena**: podpowiedź z ceny zakupu i minimalnej marży, zaokrąglona w górę do pełnych złotych brutto. Zysk widoczny tylko dla zespołu.
3. **Dodatki**: pasujące usługi i zestawy jednym kliknięciem.
4. **Klient**: nic przy samym wydruku, e-mail przy wysyłce, NIP przy firmie (resztę uzupełnia GUS).
5. **Gotowe**: Drukuj, Wyślij PDF albo Pokaż kod QR.

| Dopracowanie | Jak działa |
|---|---|
| Tryb klienta | jeden przycisk ukrywa zakup, zysk i hurtownię, gdy sprzedawca odwraca ekran; dane poufne znikają z drzewa strony, nie tylko z widoku |
| Porównanie | do trzech modeli obok siebie na jednej kartce |
| Stara cena | ostrzeżenie, gdy cena zakupu nie pochodzi z dzisiaj |
| Powrót klienta | oferta do znalezienia po numerze, telefonie albo kodzie |
| „Klient bierze” | zamienia ofertę w zaakceptowaną |
| „Rozwiń” | otwiera tę samą ofertę w pełnym edytorze bez przepisywania |

Wydruk: jedna strona A4 ze zdjęciem, najważniejszymi cechami, ceną brutto, ważnością, danymi sklepu i nazwiskiem sprzedawcy.

Szukanie w cennikach hurtowni i w towarach z Subiekta dochodzi, gdy są dane: towary z Subiekta po kroku 1.2, pliki hurtowni w fali 1B.

Mierzymy: ile szybkich ofert powstało, ile zamieniło się w sprzedaż i na jakim kroku ludzie rezygnują.

## 7. Co wchodzi w fali 1B

Oferta z arkusza (Excel, CSV), proforma z kodem QR do przelewu, potwierdzenie zamówienia, Hurtownie i opiekunowie. Opis w `prywatne/zrodla/plan-calosci-v1.8.md`. Nie budujemy ich w 1A i nie zostawiamy dla nich pustych miejsc na ekranach.
