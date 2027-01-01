# 23. E-sklep: zarządzanie sklepem internetowym

Cały sklep PRO-KOM RTV-AGD prowadzi się z tego systemu. Strona dla klientów jest osobną aplikacją (repozytorium `prokom-sklep`), a oba systemy łączy kontrakt z `25-kontrakt-sklep.md`. Decyzja: ADR 0019. Kroki: fala 1E w `14-plan-realizacji.md`. Ekrany: `prywatne/ekrany/premium/zrzuty/ES-*`.

## 1. Zasada

Ekran mówi, komu i w czym trzeba dziś pomóc. Każde zamówienie ma **jeden następny krok**. System robi rutynę, człowiek decyduje o pieniądzach i wyjątkach.

Automat nigdy: nie zamawia towaru, nie oddaje pieniędzy, nie sprzedaje poniżej najmniejszego zysku, nie obiecuje dnia dostawy, nie pisze do kogoś bez zgody, nie kasuje danych.

## 2. Miejsce w systemie

Obszar „E-sklep” w menu, klocek `apps/eshop`, moduł z przełącznikiem. Stanowiska widzą swoje ekrany:

| Stanowisko | Ekrany |
|---|---|
| właściciel | Zyski, Pulpit, Zamówienia, Ceny, Promocje, Zwroty, Ruch |
| obsługa sklepu | Pulpit, Zamówienia, Do handlowca, Wysyłki, Zwroty, Rozmowy, Produkty |
| księgowość | Płatności i faktury, Zyski, Zwroty |

Sprawy ze sklepu (cisza handlowca, uszkodzenie, zapytanie o cenę) są też na ekranie „Dziś”, jak każda inna sprawa. Pasek zna ekrany i czynności sklepu.

## 3. Ekrany

| Ekran | Plansza | Do czego | Krok |
|---|---|---|---|
| Pulpit sklepu | `ES-Start` | najpilniejsze, liczby dnia, co system zrobił sam, czy sklep działa | 1E.1, 1E.15 |
| Zamówienia | `ES-Zamowienia` | lista i tablica, zaznacz kilka i zrób jedną wiadomość | 1E.1 |
| Jedno zamówienie | `ES-Zamowienie` | etapy, co widzi klient, zysk rozpisany, historia, „gdy coś pójdzie nie tak” | 1E.1 |
| Do handlowca | `ES-Handlowiec` | gotowa wiadomość, kontrola przed wysłaniem, odpowiedzi, przypomnienia | 1E.2 |
| Wysyłki i poczta | `ES-Wysylki` | kto kiedy dostanie, maile z hurtowni, mail bez pary, stary sprzęt | 1E.3, 1E.8 |
| Robot hurtowni | `ES-Robot` | przebieg, co robi, gdy hurtownia nie odpowiada, zatrzymanie | 1E.4 |
| Ceny | `ES-Ceny` | narzut w dziale, ceny do decyzji, porównanie, bezpieczniki | 1E.5 |
| Produkty | `ES-Produkty` | co widać w sklepie, czego brakuje, dodawanie po EAN | 1E.6 |
| Karta produktu | `ES-Produkt` | opis, wymiary, cena z zyskiem na żywo, historia, gotowość | 1E.6 |
| Płatności i faktury | `ES-Platnosci` | wpłata, dokument i faktura hurtowni obok siebie, zwroty | 1E.9 |
| Zwroty i szkody | `ES-Zwroty` | trzy drogi: uszkodzenie, odstąpienie, reklamacja | 1E.10 |
| Rozmowy i koszyki | `ES-Rozmowy` | pytania, firmy, zapytania o cenę | 1E.11 |
| Koszyk dla klienta | `ES-Koszyk` | koszyk od doradcy z linkiem do zapłaty | 1E.11 |
| Promocje i zestawy | `ES-Promocje` | plan, kontrola najniższej ceny, zestawy, kody | 1E.12 |
| Wygląd sklepu | `ES-Witryna` | sekcje, kampanie, pasek, dokumenty, cofanie | 1E.13 |
| Zyski | `ES-Zyski` | dokąd idą pieniądze, działy, produkty, raport dla szefa | 1E.14 |
| Ruch w sklepie | `ES-Ruch` | od wejścia do zapłaty, źródła, czego szukają | 1E.14 |
| Klienci i opinie | `ES-Klienci` | kto wraca, opinie, paszporty | 1E.14 |
| Automaty | `ES-Automaty` | reguły z włącznikiem, wzory wiadomości | 1E.15 |
| Ustawienia sklepu | `ES-Ustawienia` | otwarty lub wstrzymany, uprawnienia, progi, zastępstwo | 1E.15 |

Telefon: `T-ES-Start`, `T-ES-Zamowienia`, `T-ES-Zamowienie`, `T-ES-Handlowiec`, `T-ES-Zwrot`, `T-ES-Rozmowa`, `T-ES-Zyski`. Tryb ciemny: `Noc-ES-Start`, `Noc-ES-Zyski`.

## 4. Zamówienie

| Etap | Klient widzi | Co go zmienia |
|---|---|---|
| czeka na wpłatę | „Czekamy na wpłatę” | zwykły przelew albo nieudana płatność |
| do handlowca | „Mamy Twoje zamówienie” | potwierdzona wpłata |
| zamówione | „Zamówione, dotrze między … a …” | człowiek klika „Wysłałem” |
| kurier w drodze | „Kurier jest dziś w drodze” | poranny mail z hurtowni albo człowiek |
| dostarczone | „Dostarczone” | drugi mail, człowiek albo klient |

Obok etapu może stać **sprawa**: brak odpowiedzi, uszkodzenie, zwrot, reklamacja, brak towaru. Sprawa nie cofa etapu i używa klocka `cases`.

Źródłem zamówienia jest sklep albo Allegro. Zamówienie z Allegro człowiek wpisuje lub wkleja, a dalej idzie tą samą drogą. Dzięki temu kroki 1E.1–1E.3 przydają się, zanim powstanie sklep.

Okno dostawy: 3–5 dni roboczych od wpłaty przez `BusinessCalendar`. Po godzinie granicznej liczymy od następnego dnia roboczego. Ta sama reguła i te same wektory co w sklepie.

## 5. Wiadomość do handlowca

- Jeden blok na zamówienie: magazyn, produkt, dokąd dostarczyć, telefon; stała stopka raz na końcu. Wzór i stopka są w ustawieniach, treść wzoru tylko w `prywatne/`.
- Kontrola przed wysłaniem: wpłata jest, cena zakupu się nie zmieniła, zapas wystarcza, magazyn najbliższy klientowi i zapasowy.
- Kolejność: **Kopiuj → wklej w komunikatorze → „Wysłałem”.** Dopiero to zmienia etap i powiadamia klienta. System nie wysyła sam.
- Wklejona odpowiedź przypisuje się do zamówień. Po 4 godzinach pracy bez odpowiedzi powstaje szkic przypomnienia.
- Brak towaru: dwa podobne modele do wyboru dla klienta albo zwrot pieniędzy.

## 6. Zysk

`zysk = sprzedaż netto − zakup netto − kurier netto − prowizja płatności netto`

- Liczy tylko serwer, `Decimal`, przez `core.domain.money`. VAT jako stawka.
- Przed fakturą zysk jest „przewidywany”. Po fakturze z hurtowni system podstawia prawdziwy zakup i pokazuje różnicę.
- „Zostaje na czysto” = zysk − reklama − zwroty i szkody − serwer i narzędzia.
- Narzut od zakupu, marża od ceny netto. Ekran zawsze nazywa, co pokazuje.
- Najmniejszy zysk na sztuce jest ustawieniem. Cena poniżej niego wymaga osoby z prawem `eshop.price.below_minimum` i powodu.

## 7. Ceny i robot

- Robot jest osobnym programem (jak program w firmie) i wysyła paczki do CRM. Pobiera wyłącznie: EAN, markę, model, cenę zakupu, dostępność, stan, magazyn. Loguje się osobnym kontem; hasło jest tylko na komputerze, na którym działa.
- **Warunek:** `08-integracje.md` wymaga pisemnej zgody hurtowni na logowanie programu. Bez niej działa tylko import pliku (§12).
- W nocy cały katalog, w dzień ceny i stany co 1–2 godziny, z odstępami. Gdy hurtownia odmawia lub zmienia stronę, robot staje i daje znać. Niczego nie obchodzi.
- Zmiana zakupu poniżej progu (start: 5%) przelicza cenę sama. Powyżej progu propozycja do decyzji. Skok ceny, zero albo brak danych zatrzymują publikację.
- Cena = zakup × (1 + narzut działu), nie mniej niż zakup + najmniejszy zysk, zaokrąglona według reguły działu.
- Historia cen sprzedaży powstaje z potwierdzeń ze sklepu (`effective_at`), więc obie strony liczą najniższą cenę z 30 dni z tych samych danych.
- Ceny u innych sprawdza człowiek albo płatna porównywarka (decyzja o koszcie). Automat nie odpytuje obcych sklepów.

## 8. Produkt i gotowość

Dane z hurtowni (`CatalogItem`) są oddzielone od treści (`ProductContent`). Gotowość karty to lista z dokumentu sklepu: zdjęcie z podstawą użycia, parametry kategorii, wymiary urządzenia i opakowania, etykieta i karta informacyjna, producent i ostrzeżenia, opis, cena z zyskiem. Każdy brak jest nazwany i prowadzi do pola.

AI może przygotować szkic opisu z parametrów przez `ai_gateway`. Nie zna ceny, a tekst publikuje człowiek.

## 9. Pojęcia i dane

| Obiekt | Najważniejsze pola |
|---|---|
| `ShopOrder`, `ShopOrderLine` | numer, źródło (sklep, Allegro), etap, okno dostawy, klient, kopia produktu i ceny, zakup (poufne) |
| `SupplierRequest`, `SupplierReply` | zamówienia, treść, kto i kiedy wysłał, odpowiedź |
| `SupplierMail` | typ, pewność rozpoznania, przypisanie; surowa treść poza AI |
| `CatalogItem` | EAN, marka, model, zakup (poufne), dostępność, magazyny (wewnętrzne), kiedy sprawdzone |
| `ProductContent` | treść, parametry ze źródłem, zdjęcia z podstawą użycia, etykieta, producent, gotowość |
| `PriceRule`, `PriceProposal`, `PublishedPrice` | narzut działu, propozycja i decyzja, historia z `effective_at` |
| `ShopPromotion`, `ShopBundle`, `ShopDiscountCode` | okresy, kwoty, limity |
| `ReturnCase` | typ, terminy, dwa wyjścia, rozliczenie z hurtownią |
| `AdvisorCart`, `ShopInquiry` | pozycje z ceną, ważność, kto przygotował |
| `StorefrontPage` | sekcje, wersja, kto opublikował |
| `SupplierSync`, `StorefrontSync` | przebieg robota, stan połączenia i porównanie nocne |

Porty: `SupplierFeed`, `SupplierMailbox`, `Storefront`, `InvoiceSource`, `CompetitorPrices`. W testach atrapy.

Uprawnienia: `eshop.view`, `eshop.order.request_supplier`, `eshop.profit.view`, `eshop.price.change`, `eshop.price.below_minimum`, `eshop.refund`, `eshop.case.manage`, `eshop.product.edit`, `eshop.storefront.publish`, `eshop.pause`.

## 10. Zwroty i szkody

| | Uszkodzenie w dostawie | Odstąpienie | Reklamacja |
|---|---|---|---|
| pierwszy ruch | zgłoszenie do hurtowni ze zdjęciami | potwierdzenie (wysyła sklep) i ustalenie odbioru | ocena i odpowiedź |
| termin wewnętrzny | 2 dni robocze od odbioru (ustawienie) | pieniądze do 14 dni | odpowiedź do 14 dni, ostrzeżenie po 7 |
| wyjście | nowy sprzęt albo pieniądze | pieniądze | naprawa, wymiana, obniżka, pieniądze |

- Niezałatwiona sprawa z hurtownią nigdy nie wstrzymuje praw klienta.
- „Oddaj pieniądze” wymaga prawa `eshop.refund`, pokazuje kwotę i zostawia powód. Wykonuje to sklep, a wynik wraca zdarzeniem.
- Rozliczenie z hurtownią (korekta, potrącenie) jest osobną listą: co nam jeszcze winni.

## 11. Automaty na start

Działają same: szkic do handlowca po wpłacie; przypomnienie o godzinie granicznej; etap po mailu „kurier jedzie”; faktura i paszport po dostarczeniu; ukrycie produktu z małym zapasem; przeliczenie ceny przy małej zmianie; prośba o opinię raz.

Pytają człowieka: cisza handlowca powyżej 4 godzin; brak towaru; mail bez pary; termin jutro, a kurier nie ruszył; zmiana zakupu od 5%.

Wyłączone: wiadomość o zostawionym koszyku (fala 4 sklepu, tylko za zgodą), wiadomość o końcu gwarancji.

Każda reguła ma włącznik, ostatnie użycia i „co by zrobiła wczoraj”.

## 12. Do ustalenia

| Nr | Sprawa | Kto | Przed krokiem |
|---|---|---|---|
| E1 | pisemna zgoda hurtowni na program z osobnego konta; alternatywa: plik z hurtowni | Krystian | 1E.4 |
| E2 | najmniejszy zysk na sztuce i kto może zejść niżej | szef | 1E.5 |
| E3 | godzina graniczna zamówień | Krystian | 1E.2 |
| E4 | kto pilnuje sklepu na co dzień i kto zastępuje | szef | 1E.1 |
| E5 | kto może oddać pieniądze i widzieć zakup | szef | 1E.9 |
| E6 | kto odbiera stary sprzęt | szef | 1E.3 |
| E7 | drobny sprzęt przy darmowej dostawie | szef | 1E.5 |
| E8 | kasa fiskalna przy telewizorach i audio, e-paragon; dotyczy też Allegro | księgowa | 1E.9 |
| E9 | skrzynka, na którą przychodzą maile hurtowni, i zgoda na jej odczyt | Krystian | 1E.8 |
