# 01. Wizja i zakres

## Po co jest ten system

PRO-KOM System to jedna aplikacja, w której każda firma i każda sprawa ma jedną kartę: zapytanie, oferta, realizacja, sprzęt, odnowienie. Strefa Biznes i Strefa Klienta to druga strona tej samej aplikacji, z osobnymi ekranami i uprawnieniami.

Zasada produktu: **inni sprzedają i zapominają, my zostajemy przy kliencie.** Z niej wynika pięć reguł, które obowiązują w każdym klocku:

1. Sprzedaż nie zamyka sprawy. Po dostawie system przypomina o telefonie z pytaniem, czy wszystko działa.
2. Oferta może podpowiedzieć tańsze wyjście, gdy klientowi wystarczy naprawa lub rozbudowa. Decyduje człowiek.
3. Karta klienta zaczyna się od tego, jak z nim rozmawiać i co mu obiecaliśmy.
4. Ekran Dziś pokazuje, komu trzeba pomóc, a nie ile sprzedano. Zysk jest w ofercie i w wynikach dla uprawnionych.
5. Miary zespołu to dotrzymane obietnice, powracający klienci i polecenia.

Zasada dla zespołu: jeśli czegoś nie ma w systemie, to się nie wydarzyło.

## Dla kogo

| Kto | Co robi w systemie | Od kiedy |
|---|---|---|
| Szef i Krystian (właściciele systemu) | wszystko; włączają moduły, nadają dostępy, zatwierdzają oferty | fala 1A |
| Paweł, informatyk i serwisant | swoje sprawy i oferty, z ceną zakupu i zyskiem | fala 1A |
| Kuba, serwis GSM i klienci biznesowi | jak Paweł, z własnym zestawem linii | fala 1A |
| Sprzedawcy w sklepach | Szybka oferta, później własny czas pracy | po odbiorze 1A |
| Klient firmowy | Strefa Biznes | pilotaż w fali 3 |
| Klient prywatny | Strefa Klienta | fala 5 |

Pierwszy ekran to Szybki zapis i decyzja właściciela o ofercie. Jeśli sprawy z terenu nie trafią do systemu, reszta nie ma znaczenia.

## Granice

| Sprawa | Gdzie żyje |
|---|---|
| Zapytania, oferty, zamówienia, montaże, wdrożenia, opieka IT, serwis u klienta | PRO-KOM System |
| Naprawy w warsztacie | prokomserwis.pl (osobny system, zostaje) |
| Faktury, KSeF, magazyn, kasa | Subiekt GT (CRM zleca i odczytuje, nie zastępuje) |
| Ewidencja przeglądów kas | SeKaFi (CRM odczytuje i przypomina) |
| Treści stron | panel Payload w repozytorium stron |
| Komputery gamingowe | panel PRO-KOM Gaming |

## Zakres w falach

Plan ma 39 pozycji dla zespołu i dwie Strefy. Budujemy falami. Następna fala rusza, gdy poprzednia jest używana na co dzień, a stare narzędzie zostało wyłączone.

| Fala | Co wchodzi | Następna rusza, gdy |
|---|---|---|
| 0. Fundament i próby | szkielet, rdzeń, program w firmie, próby: Subiekt, Sfera, SeKaFi, poczta, KSeF, pliki hurtowni | próby mają wynik, zakres pierwszego etapu jest zamknięty |
| 1A. Serce | Klienci, Sprawy i zadania, Szybki zapis, ekran Dziś, Cennik usług, Oferty, Szybka oferta | przez 2 tygodnie wszystkie nowe oferty wychodzą z systemu |
| 1B. Wygoda | Oferta z arkusza, Hurtownie, proforma i potwierdzenie zamówienia, Projekty z akceptacją, układanie pulpitu | zespół startowy używa systemu codziennie |
| Obok: Czas pracy | rejestracja i urlopy, potem premie | wyniki zgodne z obecnym narzędziem przez 2 miesiące (nie blokuje innych fal) |
| 2. Kontakt i pieniądze | Poczta, Połączenia, Należności, Kalendarz, Firma teraz, Sprzedaż i wyniki, akceptacja z linku, silnik reguł | każde zapytanie ma opiekuna, zysk zgadza się z Subiektem |
| 3. Po sprzedaży | Zlecenia, Zakupy, dokumenty zlecane Subiektowi, Kasy i odnowienia, Umowy, Opieka IT, pilotaż Strefy Biznes | terminy i zlecenia prowadzone w systemie |
| 1E. E-sklep | zamówienia ze sklepu internetowego i Allegro, hurtownia, ceny, zwroty, zysk (`23-e-sklep.md`) | osoba zastępująca prowadzi jeden dzień sklepu bez pomocy |
| 5S. Sklep stacjonarny | dzień sklepu, towar, cenówki, dostawy, kasa, wyniki (`24-sklep-stacjonarny.md`) | sprzedawca pracuje na systemie tydzień |
| 4. Kanały | Telefony, automatyczny odczyt Allegro, Przetargi, Gwarancje, Faktury kosztowe, Strefa Biznes dla wszystkich | firmy z pilotażu same akceptują oferty i zgłaszają awarie |
| 5. Osoby prywatne | Sklep i serwis, Strefa Klienta | oba sklepy codziennie obsługują Strefę |

Pełna lista pozycji jest w `prywatne/zrodla/plan-calosci-v1.8.md`. Szczegółowe kroki mają fale 0, 1A, 1E i 5S (`14-plan-realizacji.md`). Kolejne fale rozpisujemy po odbiorze poprzedniej, bo uwagi z używania zmienią ich zakres.

### Pierwsza część

W fali 1A najpierw powstaje to, co da się pokazać na prawdziwych danych: Szybki zapis, Sprawa, ekran Dziś i karta Klienta. Dopiero potem Oferty. Pierwsza część jest udana, gdy:

- szef sam zapisał w systemie prawdziwą sprawę,
- Paweł i Kuba zamknęli sprawę bez pytania, gdzie co jest,
- są liczby „przed” i pierwsze liczby „po”.

## Pięć silników

Większość modułów to ten sam mechanizm z inną nazwą. Budujemy pięć silników, a kolejne moduły są głównie ustawieniami i ekranami.

| Silnik | Co potrafi | Co z niego powstaje |
|---|---|---|
| Sprawa z etapami | opiekun, etap, lista kontrolna, limit czasu | sprzedaż, zlecenia, opieka IT, przetargi, reklamacje, projekty |
| Pozycja z ceną | zakup, sprzedaż, zysk, VAT, źródło ceny | oferty, Szybka oferta, arkusze, zakupy, telefony, Allegro, usługi |
| Termin | data, uprzedzenie, osoba, co dalej | przeglądy, umowy, licencje, gwarancje, należności, zasoby |
| Tekst i plik | źródło, klient, dostęp, wyszukiwanie | poczta, notatki, dokumenty, baza wiedzy |
| Zdarzenie i reguła | co się stało i co ma z tego wynikać | powiadomienia, przypomnienia, automaty |

Silnik powstaje przy pierwszym module i rośnie przy drugim. Nie budujemy go na zapas.

## Czego nie budujemy

Własnego programu do faktur i magazynu, ewidencji przeglądów kas, newslettera do wszystkich, własnej analityki stron, rozmów głosowych, płatności online, pełnej księgowości, naliczania składek i podatku od wypłat. Mikroserwisów, osobnej bazy wektorowej i własnej platformy agentów też nie.

Kupujemy zamiast budować: centralę telefoniczną, SMS-y, podpis kwalifikowany, płace netto, menedżer haseł.

## Zamrożenie zakresu

Do odbioru fali 1A zakres jest zamknięty. Nowy pomysł trafia do `90-pomysly-pozniej.md`. Wchodzi do planu tylko wtedy, gdy zastępuje coś innego, i tylko decyzją Krystiana (zmiana planu jest na liście „stop”).
