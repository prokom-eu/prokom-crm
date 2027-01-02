# 04. Model danych

W środku jest klient. Obiekty projektujemy od razu w całości, nawet jeśli ekrany powstaną później, bo zmiana modelu po starcie jest najdroższa. Ten dokument opisuje szczegółowo obiekty fal 0 i 1A. Obiekty późniejszych fal są wymienione, żeby było wiadomo, gdzie się wepną. Nie tworzymy dla nich pustych tabel.

## 1. Zasady wspólne

| Zasada | Jak |
|---|---|
| Stały identyfikator | klucz główny to UUID w wersji 7 (ADR 0009); nigdy się nie zmienia i nie jest używany ponownie |
| Czytelny numer | sprawa i oferta mają numer dla ludzi, nadawany przez bazę w chwili zapisu |
| Scalenie zostawia ślad | scalony rekord dostaje `merged_into`; stare linki prowadzą do nowego |
| Historia zamiast nadpisania | ceny zakupu, stawki cennika, progi i warunki mają `valid_from` i `valid_to` |
| Wersja do edycji równoległej | obiekty edytowane przez ludzi mają `version` (liczba) |
| Klasa danych | każde pole, także techniczne, ma klasę: publiczne, wewnętrzne, poufne, nigdy dla AI (`05-rdzen.md` §5) |
| Usuwanie | rekordów z historią nie usuwamy, tylko archiwizujemy; usunięcie danych osobowych na żądanie to osobna czynność ze śladem |
| Czas | znaczniki czasu ze strefą, w bazie UTC |
| Pieniądze | `NUMERIC(12,2)` i waluta; ilości `NUMERIC(12,3)` |
| Odniesienie między klockami | `ObjectRef`: typ (`customer`, `case`, `offer`, `draft`…) i identyfikator, bez klucza obcego (`core/domain/ids.py`) |

## 2. Rdzeń

| Obiekt | Najważniejsze pola | Uwagi |
|---|---|---|
| `StaffUser` | e-mail, imię i nazwisko, rola startowa, aktywny, drugi składnik, ostatnie logowanie | konta pracowników |
| `LoginAddress` | zdarzenie, adres IP, kiedy | skąd przyszła nieudana próba logowania; da się usunąć (`05` §1) |
| `AccessSwitch` | osoba, rodzaj (linia, ceny zakupu, eksport, skrzynka), której linii dotyczy, włączony | przełączniki dostępu przy osobie |
| `Event` | typ, wersja formatu, kiedy, rodzaj sprawcy (człowiek, automat, agent, klient), sprawca, w czyim imieniu, numer łączący, przedmiot (`ObjectRef`), klient, sprawa, treść (przed i po), klasa danych | tylko dopisywanie |
| `EventDelivery` | zdarzenie, odbiorca, liczba prób, następna próba | doręczenie, które czeka (`03` §5) |
| `IdempotencyRecord` | klucz, sprawca, czynność, skrót danych wejściowych, wynik, kiedy | chroni przed podwójnym wykonaniem (`05` §4) |
| `ModuleSwitch` | moduł, włączony, dla kogo (firma albo osoba), kto i kiedy zmienił | wyłączenie nie usuwa danych |
| `Setting` | klucz, wartość, `valid_from`, `valid_to`, kto zmienił | czasy odpowiedzi, ważność ofert |
| `Notification` | odbiorca, treść, przedmiot, przeczytane | w fali 1A tylko w aplikacji |
| `StoredFile` | właściciel (`ObjectRef`), nazwa, typ, rozmiar, SHA-256, klasa danych, kto i kiedy dodał | treść w magazynie plików |
| `Proposal` | rodzaj, na czym się opiera, treść, autor (automat lub agent), decyzja człowieka, co zmienił, skutek | wspólny obiekt każdej podpowiedzi |
| `AiCall` | kto pytał, cel, które rekordy i teksty, model, tokeny, koszt w USD, początek i koniec | bez treści pytania i odpowiedzi; klocek `ai_gateway` (`10` §3) |
| `Preferences` | osoba, tryb, zestaw, wielkość tekstu, szerokość i zwinięcie menu | brak wiersza to zwykły wygląd |
| `Feedback` | ekran, treść, autor | przycisk „Uwaga” na każdym ekranie |

## 3. Klienci (`apps/customers`)

| Obiekt | Najważniejsze pola | Powiązania |
|---|---|---|
| `Customer` | typ (firma, osoba, instytucja), nazwa, nazwa skrócona, NIP, REGON, opiekun, linie, źródło, kto polecił, jak z nim rozmawiać, stan (aktywny, scalony, zarchiwizowany), `merged_into`, płatnik | ma osoby, adresy, sprawy; później urządzenia i umowy |
| `Address` | rodzaj (siedziba, dostawa, instalacja), ulica, kod, miejscowość | należy do klienta |
| `Contact` | imię, nazwisko, rola, telefon (E.164), e-mail, główna osoba | należy do klienta |
| `Consent` | osoba, kanał (e-mail, SMS, telefon, Strefa), cel, numer albo adres, którego dotyczy, kiedy udzielona, kiedy cofnięta, skąd pochodzi, wersja treści | zgoda osobno dla każdego kanału |
| `ExternalRef` | klient, system (Subiekt, SeKaFi, prokomserwis), identyfikator w tym systemie | łączy kartę z rekordami w innych programach |
| `DuplicateCandidate` | dwie karty, powód (NIP, telefon, e-mail, nazwa), decyzja (ta sama, osobna), kto zdecydował | lista podwójnych do decyzji |
| `CustomerMerge` | która karta w którą, wersja karty docelowej, co przeszło, pola sprzed scalenia, kto i kiedy, kiedy cofnięto | pozwala cofnąć scalenie |

Uwagi projektowe:

- **NIP nie jest unikalny.** Szkoły i jednostki gminy kupują na NIP gminy. Karta jednostki wskazuje płatnika (`payer`), czyli kartę nabywcy z faktury. Ten sam NIP na dwóch kartach daje ostrzeżenie i decyzję człowieka, a nie błąd bazy.
- Osoba prywatna nie ma NIP. Rozpoznajemy ją po telefonie i e-mailu.
- Pole „jak z nim rozmawiać” jest poufne i nigdy nie trafia do Strefy.
- „Kto polecił” wskazuje inną kartę klienta. Zapisujemy to od pierwszego dnia, bo później nie da się tego odtworzyć.

## 4. Sprawy i zadania (`apps/cases`, `apps/tasks`)

| Obiekt | Najważniejsze pola | Powiązania |
|---|---|---|
| `Pipeline` | linia, rodzaj sprawy, nazwa | ma etapy |
| `Stage` | nazwa, kolejność, czy końcowy | należy do procesu |
| `StageGate` | etap, warunek (kod reguły), komunikat dla człowieka | „bez czego nie przejdzie dalej” |
| `Case` | numer, klient (może być pusty przy szybkiej ofercie przy ladzie), rodzaj, linia, etap, tytuł, opis, szacowana wartość netto, opiekun, następny krok (tekst i termin), termin obiecanej odpowiedzi, pierwsza odpowiedź, stan (otwarta, wygrana, przegrana, anulowana), powód i zdanie „dlaczego”, źródło, `version` | łączy oferty, zadania, obietnice, komentarze; później maile i zlecenia |
| `OutcomeReason` | wynik (wygrana, przegrana, anulowana), nazwa, aktywny | krótka lista do wyboru |
| `Task` | tytuł, wykonawca, termin, wykonane (kiedy, kto), przedmiot (`ObjectRef`), pochodzenie (człowiek, agent, reguła), kto dodał, `version` | przy dowolnym obiekcie; klient zapisany w chwili dodania, więc przy sprawie klienta czytamy ze sprawy |
| `Promise` | treść, kto obiecał, komu (osoba kontaktowa), termin, dotrzymane (kiedy, kto oznaczył), pochodzenie, kto zapisał, przedmiot | Słowo |
| `Comment` | przedmiot, autor, treść, wzmianki, źródło, klasa danych, trzymane do | komentarze z @osobą; zaufanie (nasze albo obce) wynika ze źródła |

Uwagi projektowe:

- Sprawa otwarta zawsze ma opiekuna i następny krok z terminem, poza nową sprawą „do wzięcia” (`06-klienci-sprawy.md` §2). To warunek zapisu, także w bazie, nie zalecenie.
- Zamknięcie sprawy wymaga wyniku i powodu z listy. Cel jakości: 90% zamkniętych spraw ma klienta, wynik i powód.
- Czas od zgłoszenia do pierwszej odpowiedzi zapisujemy od pierwszego dnia, w godzinach pracy firmy.
- Etapy procesów z planu są danymi startowymi (`06-klienci-sprawy.md` §2). Edycja na ekranie Ustawień wchodzi w fali 1B.

## 5. Szybki zapis (`apps/capture`)

| Obiekt | Najważniejsze pola | Powiązania |
|---|---|---|
| `Draft` | autor, tekst, telefon tak, jak go wpisano, zdjęcia i PDF jako pliki szkicu, kto dokończy, „klient czeka dziś”, stan (otwarty, dokończony, odrzucony z powodem), w co się zmienił (`ObjectRef`), czas zapisu na urządzeniu, kiedy przypomnieć. NIP, znany klient i to, czego brakuje, liczą się przy odczycie | zmienia się w klienta, sprawę, ofertę albo zadanie |

Identyfikator z urządzenia jest kluczem idempotencji zapisu i chroni przed podwójnym zapisem, gdy telefon wysyła kolejkę po odzyskaniu zasięgu. Szkic nigdy nie znika sam.

## 6. Katalog i oferty (`apps/catalog`, `apps/offers`)

| Obiekt | Najważniejsze pola | Powiązania |
|---|---|---|
| `Product` | nazwa, EAN (GTIN-13), symbol producenta, marka, kategoria, parametry, zdjęcie, stawka VAT, jednostka, źródło | kopiowany do pozycji |
| `PurchasePrice` | produkt, hurtownia, kwota netto, waluta, data, źródło (faktura z Subiekta, KSeF, cennik, ręcznie), `valid_from`, `valid_to` | historia cen zakupu |
| `ServiceItem` | nazwa, opis, linia (pusta: wszystkie), jednostka, stawka VAT | Cennik usług |
| `ServiceRate` | usługa, cena netto, koszt firmy, przewidywany czas, znacznik „przykładowa”, `valid_from` | nowa stawka to nowy wiersz; obowiązuje najnowsza z datą nie późniejszą niż dany dzień |
| `Bundle`, `BundleItem` | nazwa; produkt albo usługa i ilość | gotowe zestawy |
| `OfferNumber` | linia, rok, miesiąc, ostatni numer | licznik numerów |
| `Offer` | numer, rodzaj (pełna, szybka), sprawa, klient (może być pusty), linia, stan najnowszej wersji, przyjęty wariant, co powiedział klient przy odmowie, „klient czeka do” (`answer_due_at`) i czy godzinę podał klient, `version` | należy do sprawy, ma wersje; linia ze sprawy mówi, kto ofertę widzi |
| `OfferVersion` | numer wersji, wystawca, sposób liczenia (od netto, od brutto), ważna do, układ (zestaw z sumą, porównanie wariantów), włączone bloki szablonu, wstęp, warunki, „tańsze wyjście”, klient, który ją dostał, i jego nazwa, NIP i adres z chwili wysłania, tak samo nazwisko wystawcy, wysłana i od tej chwili zamrożona (kiedy, kto) | po wysłaniu tylko do odczytu, pilnuje tego także baza |
| `OfferPdf` | wersja, skrót treści w magazynie plików, rozmiar, kiedy powstał | jeden plik na wysłaną wersję; baza nie pozwala go zmienić ani usunąć |
| `OfferLink` | wersja, skrót tokenu, token zaszyfrowany, kiedy powstał, kiedy zamknęła go odmowa klienta | jeden link na wersję; termin to ostatni dzień ważności oferty |
| `OfferMail` | wersja, adres, temat, treść, kto i kiedy kazał wysłać, kiedy wyszedł albo kiedy i dlaczego system przestał próbować | wersja może mieć kilka maili |
| `OfferVariant` | nazwa, kolejność, sumy (netto, VAT, brutto i według stawek), **sprzedaż i koszt pozycji ze znanym zakupem, zysk, marża, narzut, liczba pozycji bez zakupu** | należy do wersji |
| `OfferLine` | kolejność, `version` (liczy zmiany tej pozycji), rodzaj (produkt, usługa, tekst), produkt albo usługa z katalogu, nazwa, opis, parametry i zdjęcie (kopie), ilość, jednostka, stawka VAT, cena wpisana i jej rodzaj (netto, brutto), rabat, cena jednostkowa netto i brutto po rabacie, wartość, **zakup netto, data i źródło zakupu, hurtownia, ważność ceny zakupu, notatka wewnętrzna** | pola pogrubione są poufne |
| `Approval` | wersja oferty, kto prosi i kiedy, kto decyduje (właściciel albo zastępca) i kiedy, decyzja (zatwierdzona, do poprawy, cofnięta przez zespół, ominięta przez wysłanie bez szefa), uwaga, kto i kiedy ją otworzył, ostatni krok licznika, unieważniona (kiedy, przez kogo, co się zmieniło) | jedna aktywna decyzja na wersję; nic nie usuwamy |
| `ApprovalDelegate` | osoba, pierwszy i ostatni dzień, kto i kiedy ustawił, zakończone wcześniej | zastępstwo właściciela |
| `UnapprovedSend` | wersja oferty, kto wysłał, powód (z listy albo własny), kiedy, jaki był wtedy termin, kto i kiedy zobaczył | tylko dopisywanie; nigdy nie udaje zatwierdzenia |
| `OfferMember` | oferta, osoba, rola (prowadzi, pomaga), od kiedy | najwyżej jeden prowadzący; bez niego oferta jest do wzięcia |
| `OfferComment` | oferta, autor, treść, kiedy, pozycja (opcjonalnie) | wewnętrzne; nigdy w publicznym serializerze |

Trzy decyzje, które warto rozumieć:

- Pozycja kopiuje dane produktu, a nie tylko na niego wskazuje. Zmiana w katalogu nie zmienia oferty sprzed miesiąca.
- Numer oferty nadaje baza przy zapisie, z osobnego licznika dla linii i miesiąca. Dwie osoby nie dostaną tego samego numeru.
- Wysłana wersja jest zamrożona razem z sumami i plikiem PDF. Poprawka to nowa wersja.

EAN nie jest unikalnym kluczem produktu: hurtownie mylą kody, a ten sam towar bywa w wersji outlet.

## 7. Program w firmie (`apps/bridge`)

| Obiekt | Najważniejsze pola | Uwagi |
|---|---|---|
| `BridgeClient` | nazwa, skrót tokenu, kiedy token wycofano, ostatni kontakt, wersja programu | jeden wpis na instalację; nowy token zastępuje poprzedni |
| `Batch` | klient mostu, rodzaj danych, wersja formatu, identyfikator paczki, liczba rekordów, stan, kod błędu | paczka przyjęta raz, powtórka jest pomijana; odrzucona zostaje bez rekordów i może wejść pod tym samym numerem, gdy CRM pozna jej format |
| `StagedRecord` | paczka, rodzaj, identyfikator w źródle, treść, skrót treści | poczekalnia; do klocków trafia przez ich `application` |
| `TokenRefusal` | klient mostu (gdy wiadomo, czyj był token), kiedy | próba wejścia ze złym albo wycofanym tokenem; najwyżej jeden wpis na 10 minut |

Dane z Subiekta nie nadpisują kart po cichu. Różnica między kartą a źródłem jest propozycją do decyzji albo aktualizacją pól oznaczonych jako „prowadzone przez Subiekta”.

## 8. Obiekty późniejszych fal

| Obiekt | Klocek | Fala |
|---|---|---|
| Hurtownia, opiekun po stronie hurtowni | `suppliers` | 1B |
| Wpis czasu, urlop, grafik | `timesheets` | obok 1 i 2 |
| Skrzynka, wątek, wiadomość, reguła podziału | `mail` | 2 |
| Połączenie telefoniczne | `calls` | 2 |
| Należność, przypomnienie | `receivables` | 2 |
| Zlecenie, zamówienie zakupu, dokument zlecony Subiektowi | `orders` | 3 |
| Urządzenie, przegląd, umowa | `devices`, `contracts` | 3 |
| Konto klienta, dostęp do firmy | `portal` | 3 |
| Koszt | `expenses` | 4 |

Miejsca, w które się wepną, już istnieją: `ObjectRef`, zdarzenia, zadania, pliki, uprawnienia, przełączniki modułów.

## 9. Co zapisujemy od pierwszego dnia

Tego nie da się odtworzyć później:

- powód wygranej i przegranej,
- cenę zakupu z datą i źródłem,
- czas od zapytania do odpowiedzi,
- kto i co poprawił w szkicu albo propozycji,
- kto polecił klienta,
- jedno zdanie „dlaczego” przy ważnej decyzji.

Każde z tych pól jest wyborem z listy albo jednym zdaniem. Długich formularzy nikt nie wypełni.
