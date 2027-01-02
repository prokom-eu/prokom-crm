# 02. Słownik

Te same słowa znaczą to samo w rozmowie, na ekranie i w kodzie. Kod i identyfikatory są po angielsku, interfejs i dokumentacja po polsku (ADR 0008). Nowe pojęcie dopisz tutaj w tym samym PR, w którym pojawia się w kodzie.

## Pojęcia

| Po polsku | W kodzie | Znaczenie |
|---|---|---|
| klient | `Customer` | firma, osoba prywatna albo instytucja; środek całego modelu |
| typ klienta | `CustomerKind`: `COMPANY`, `PERSON`, `INSTITUTION` | instytucja to urząd, szkoła, szpital (inny proces: przetarg, zapytanie ofertowe) |
| osoba kontaktowa | `Contact` | człowiek po stronie klienta; może mieć później konto w Strefie |
| opiekun | `owner` | pracownik odpowiedzialny za klienta albo sprawę; zawsze jedna osoba |
| linia | `BusinessLine`: `BIZNES`, `INSTALACJE`, `SOFTWARE`, `SKLEPY` | linia firmy; decyduje o procesie, barwach PDF i czasie odpowiedzi |
| sprawa | `Case` | wszystko, co trzeba doprowadzić do końca dla klienta; jedno słowo zamiast „zapytanie”, „szansa”, „lead” |
| rodzaj sprawy | `CaseKind`: `SALE`, `REQUEST`, `TENDER`, `COMPLAINT` | sprzedaż, zgłoszenie, przetarg, reklamacja |
| zapisany widok | `SavedView` | układ (tablica albo lista) i filtry spraw pod własną nazwą, dla jednej osoby |
| proces | `Pipeline` | lista etapów dla linii; dane w bazie, nie kod |
| etap | `Stage` | krok procesu, np. „oferta”, „negocjacje” |
| warunek przejścia | `StageGate` | bez czego sprawa nie przejdzie dalej, np. NIP i potrzeba |
| następny krok | `next_step` | co i kiedy zrobimy; sprawa otwarta zawsze go ma |
| wynik i powód | `outcome`, `outcome_reason` | wygrana, przegrana, anulowana; powód z krótkiej listy i jedno zdanie |
| zadanie | `Task` | kto, kiedy, czego dotyczy; przy dowolnym obiekcie |
| Słowo | `Promise` | obietnica złożona klientowi: „oddzwonię”, „wyślę do piątku”; ma osobę i termin |
| szkic | `Draft` | to, co złapał Szybki zapis; zmienia się w klienta, sprawę, ofertę lub zadanie |
| Szybki zapis | `capture` (klocek) | zapis w kilka sekund głosem, zdjęciem, tekstem albo numerem telefonu |
| oferta | `Offer` | propozycja dla klienta w ramach sprawy; ma numer i wersje |
| wersja oferty | `OfferVersion` | treść oferty w danej chwili; po wysłaniu zamrożona |
| wariant | `OfferVariant` | zestaw z sumą albo jedna z opcji do porównania |
| pozycja | `OfferLine` | wiersz oferty; kopiuje dane produktu |
| produkt | `Product` | towar w katalogu: nazwa, EAN, parametry, zdjęcie |
| usługa z cennika | `ServiceItem` | montaż, konfiguracja, dojazd, godzina pracy: cena, koszt, czas |
| stawka usługi | `ServiceRate` | cena, koszt firmy i czas usługi od podanego dnia |
| zestaw | `Bundle` | gotowe połączenie towaru i pracy |
| cena zakupu | `purchase_price` | ile płacimy hurtowni; zawsze z datą i źródłem |
| zysk | `profit` | sprzedaż netto minus zakup netto |
| narzut | `markup` | zysk podzielony przez **zakup** |
| marża | `margin` | zysk podzielony przez **sprzedaż** |
| zatwierdzenie oferty | `Approval` | decyzja właściciela systemu albo zastępcy o konkretnej wersji pełnej oferty |
| wysłanie bez szefa | `UnapprovedSend` | wysłanie oferty bez zatwierdzenia, z powodem i natychmiastową wiadomością do właściciela |
| klient czeka do | `answer_due_at` | termin, do którego klient ma dostać ofertę |
| prowadzący i pomagający | `OfferMember` | jedna osoba odpowiada za ofertę, inne mogą w niej pracować |
| zastępstwo | `ApprovalDelegate` | osoba, która zatwierdza za właściciela do wskazanego dnia |
| panel napraw | (zewnętrzny) | program serwisu w prokomserwis.pl; źródło napraw |
| zgoda na kontakt | `Consent` | zgoda osoby na wiadomości, osobno dla każdego kanału, z datą |
| hurtownia | `Supplier` | dostawca towaru; karta z kontaktem i warunkami (fala 1B) |
| zlecenie | `WorkOrder` | praca do wykonania po wygranej ofercie albo zgłoszeniu (fala 3) |
| zamówienie zakupu | `PurchaseOrder` | co zamawiamy w hurtowni (fala 3) |
| urządzenie | `Device` | sprzęt klienta z numerem seryjnym (fala 3) |
| E-sklep | `eshop` (klocek) | zarządzanie sklepem internetowym w tym systemie; sama strona sklepu to osobna aplikacja (fala 1E) |
| zamówienie sklepu | `ShopOrder` | zakup klienta w sklepie internetowym albo na Allegro; nie mylić z zamówieniem zakupu |
| wiadomość do handlowca | `SupplierRequest` | gotowa prośba do hurtowni o wysyłkę; wysyła ją człowiek |
| zwrot albo szkoda | `ReturnCase` | uszkodzenie w dostawie, odstąpienie od umowy albo reklamacja |
| koszyk od doradcy | `AdvisorCart` | koszyk złożony przez pracownika, z linkiem do zapłaty |
| oferta hurtowni | `CatalogItem` | zakup, stan i dostępność z hurtowni; oddzielone od treści produktu (`ProductContent`) |
| Sklep stacjonarny | `store` (klocek) | dział dla osoby za ladą (fala 5S) |
| punkt | `StorePoint` | sklep firmy z własnym magazynem w Subiekcie |
| zatowarowanie | `ReplenishmentList` | propozycja, co zamówić do sklepu i dlaczego; zamawia człowiek |
| cenówka | `PriceTagJob` | wydruk etykiet na półkę |
| zamknięcie kasy | `CashClosing` | policzona gotówka i powód różnicy na koniec dnia |
| umowa | `Contract` | stała usługa z początkiem, końcem i ceną (fala 3) |
| wpis czasu | `TimeEntry` | start, koniec, przerwa (klocek Czas pracy) |
| zdarzenie | `Event` | zapis, że coś się stało: co, kto, kiedy, człowiek, automat czy agent |
| czynność | `Action` (funkcja w `application/commands.py`) | przypadek użycia, np. „wyślij ofertę”; używa go ekran i AI |
| pytanie do AI | `AiCall` | jedno wywołanie modelu: kto, po co, o jakich rekordach, za ile; bez treści |
| propozycja | `Proposal` | podpowiedź automatu lub AI: na czym się opiera, kto ją przyjął, co zmienił |
| pracownik | `StaffUser` | konto w panelu |
| konto klienta | `PortalAccount` | konto w Strefie; osobny model i osobna sesja |
| Strefa | `portal` (klocek) | Strefa Biznes i Strefa Klienta |
| program w firmie | `agent/` (katalog), `bridge` (klocek) | usługa na komputerze w firmie, która czyta Subiekta i SeKaFi i wysyła dane do CRM |
| Asystent | `asystent/` (katalog) | osobna usługa AI; wchodzi po fali 1 |
| bramka AI | `ai_gateway` (klocek) | jedyne miejsce, które rozmawia z modelem |
| stanowisko | `Workspace` | układ menu i ekran startowy dla rodzaju pracy; nie jest uprawnieniem |
| pasek | `command_bar` (ekran), `command` (rdzeń) | pole u góry: szukanie i polecenia; wynik polecenia to propozycja |
| osobiste ustawienia | `Preference` | wygląd i układ zapisane przy koncie |
| zaproszenie | `PortalInvitation` | jednorazowy link, z którego klient ustawia sposób wejścia |
| klocek | aplikacja Django w `backend/apps/` | moduł z własnymi tabelami i granicą |
| rdzeń | `backend/core/` | wspólne mechanizmy; nie zna żadnego klocka |
| powiadomienie | `Notification` | wiadomość w aplikacji dla jednej osoby o jednym zdarzeniu |
| plik | `StoredFile` | dokument albo zdjęcie przypięte do rekordu; prawa bierze z rekordu |
| uwaga | `Feedback` | co ktoś z zespołu myśli o ekranie; nie mylić z notatką o kliencie |

## Pary, których nie wolno mylić

| Nie myl | Dlaczego |
|---|---|
| narzut i marża | zakup 100 zł: narzut 10% daje 110 zł, marża 10% daje 111,11 zł |
| zatwierdzenie oferty i zgoda na kontakt | pierwsze to decyzja właściciela systemu o wersji oferty, druga to zgoda klienta na wiadomości |
| sprawa i zadanie | sprawa ma klienta, etap i wynik; zadanie to jedna rzecz do zrobienia |
| „działa” i „bez zgłoszeń” | „działa” mówimy tylko o sprzęcie, który nadzorujemy |
| „przekazane” i „załatwione” | przekazanie komuś sprawy jej nie kończy |
| oferta i wersja oferty | numer należy do oferty; treść i sumy do wersji |
| netto i brutto | każda kwota w kodzie i na ekranie mówi, którą jest |

## Słowa, których nie używamy w interfejsie

Lead, szansa, deal, ticket, pipeline, workflow, dashboard. Zamiast nich: sprawa, zgłoszenie, etapy, proces, pulpit.
