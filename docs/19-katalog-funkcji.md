# 19. Katalog funkcji

Jedna lista wszystkiego, co ma robić system: 42 funkcje zespołu w siedmiu obszarach, obie Strefy i ekrany publiczne. Nazwy i fale są te same co w dokumentacji dla szefa (`prywatne/zrodla/dokumentacja-dla-szefa.pdf`, wersja 1.4) i w menu na ekranach (`prywatne/ekrany/`). Działy E-sklep i Sklep stacjonarny doszły 1 stycznia 2027 i mają osobny dokument dla szefa.

Jak czytać:

- **Fala** mówi, kiedy funkcja wchodzi do pracy. Kroki fal 0, 1A, 1E i 5S są w `14-plan-realizacji.md`. Dalsze fale rozpisujemy po odbiorze poprzedniej (`prompty/06-rozpisanie-fali.md`).
- **Ekran** to nazwa planszy w `prywatne/ekrany/premium/zrzuty/` (plik `.jpg`) i w `prywatne/ekrany/premium/zrodla/` (plik `.dc.html`). Ekrany fal 2–5 pokazują kierunek, nie gotowy projekt.
- **Klocek** to aplikacja Django w `backend/apps/`. Gwiazdka oznacza propozycję nazwy dla dalszej fali: ostateczną nazwę i granice ustala rozpisanie fali i ADR.
- **Gotowe, gdy** to sprawdzian z używania, nie z kodu. Dla fali 1A obowiązują kryteria akceptacji kroków. Puste pole oznacza: do ustalenia przy rozpisaniu fali.
- Zasada zakresu: funkcja spoza tej listy trafia do `90-pomysly-pozniej.md`, nie do kodu.

## Liczby

| Fala | Ile funkcji | Narastająco |
|---|---|---|
| 1A | 6 | 6 |
| 1B | 5 | 11 |
| 1E (E-sklep i Allegro) | 2 | 13 |
| obok fal (Czas pracy) | 1 | 14 |
| 2 | 11 | 25 |
| 3 | 7 | 32 |
| 4 | 4 | 36 |
| 5 | 1 | 37 |
| 5S (Sklep stacjonarny) | 1 | 38 |
| od fali 2 | 4 | 42 |

## Dziś: start dnia na jednym ekranie

| Funkcja | Fala | Co robi | Po co firmie | Ekran | Klocek | Gotowe, gdy |
|---|---|---|---|---|---|---|
| **Szybki zapis** | 1A | sprawa zapisana głosem, zdjęciem albo tekstem w kilka sekund; system przypomina o uzupełnieniu tego samego dnia (szczegóły: `06-klienci-sprawy.md`) | sprawy z terenu trafiają do zespołu, a nie do pamięci | pasek u góry (`22-pasek.md`), `T-Zapis` | `capture` | właściciel zapisuje nową sprawę w mniej niż 15 sekund, a żaden szkic nie znika bez decyzji |
| **Sprawy i zadania** | 1A | każda sprawa ma opiekuna, etap i następny krok; zadania z terminem i przypomnieniem (szczegóły: `06-klienci-sprawy.md`) | żadne zapytanie nie zostaje bez reakcji | `Sprawy`, `Sprawa`, `Zadania`, `Main`, `T-Dzis` | `cases`, `tasks`, `today` | KA kroków 1.4–1.6 i 1.9 w `14-plan-realizacji.md` |
| **Układanie pulpitu** | 1B | każdy ustawia swój ekran „Dziś”; pasek „Wymaga reakcji” jest stały | każda rola widzi to, co dla niej ważne | `Pulpit` | `today` | nowa osoba pracuje na domyślnym widoku bez szkolenia z ustawień, a każdy sam ukrywa to, czego nie używa |
| **Poczta** | 2 | wszystkie skrzynki w systemie, z zakładkami; mail klienta staje się sprawą | każdy mail ma opiekuna | `Poczta` | `mail` * |  |
| **Połączenia** | 2 | numer 883 200 151 dzwoni na kilku telefonach; nieodebrane połączenie zakłada zadanie „oddzwoń” | nieodebrany telefon to nie stracony klient | `Polaczenia` | `calls` * |  |
| **Kalendarz** | 2 | wizyty, montaże, urlopy i rezerwacja auta w jednym planie | wyjazdy bez kolizji i pustych przebiegów | `Kalendarz` | `calendar` * |  |
| **Rozmowy** | 3 | komentarze przy sprawie, potem jeden kanał firmowy | ustalenia o kliencie zostają przy kliencie | `Rozmowy` | `chat` * |  |
| **Moje miejsce** | 2 | prywatne notatki, dziennik, pliki i linki każdego pracownika; notatkę można zamienić na zadanie albo dodać do klienta | pomysły i ustalenia nie giną na kartkach | `Moje`, `T-Moje` | `notes` * | nikt poza autorem nie odczyta notatki przez panel ani API, a test próbuje tego kontem właściciela systemu |

## Sprzedaż: od zapytania do oferty

| Funkcja | Fala | Co robi | Po co firmie | Ekran | Klocek | Gotowe, gdy |
|---|---|---|---|---|---|---|
| **Klienci** | 1A | karta firmy i osoby: sprzęt, zakupy z Subiekta, oferty, dokumenty, dane z GUS po NIP (szczegóły: `06-klienci-sprawy.md`) | wiedza o kliencie należy do firmy | `Klienci`, `Klient`, `NowyKlient`, `Duplikaty`, `T-Klienci`, `T-Klient` | `customers` | KA kroków 1.1–1.3 |
| **Oferty** | 1A | oferta z wersjami; pełna przechodzi przez właściciela z licznikiem czasu; dwie osoby mogą pracować naraz; numer nadaje baza; zysk policzony przed wysłaniem; PDF i mail z jednego miejsca (szczegóły: `07-oferty.md`) | oferta w minuty, w jednym stylu | `Oferty`, `OfertaEdytor`, `OfertaSzef`, `P-Oferta`, `T-Oferty`, `T-Zgoda`, `T-BezSzefa` | `offers` | KA kroków 1.13–1.17 |
| **Szybka oferta** | 1A | oferta przy ladzie w około dwie minuty, na papierze lub mailem (szczegóły: `07-oferty.md`) | klient wychodzi ze sklepu z ofertą | `SzybkaOferta` | `offers` | nowa osoba po krótkim pokazie robi ofertę w dwie minuty, a wydruk i mail nie zawierają ceny zakupu |
| **Cennik usług** | 1A | robocizna, montaż, dojazd i zestawy z ceną i kosztem (szczegóły: `07-oferty.md`) | praca ludzi jest w cenie, a nie gratis | `Cennik` | `catalog` | KA kroku 1.12 |
| **Oferta z arkusza** | 1B | cennik hurtowni albo lista klienta zamieniona w ofertę z naszymi cenami | duże zapytania i przetargi bez przepisywania | `Arkusz` | `offers` (import arkuszy) * | prawdziwe pliki z AB, Action, SMTR i GT oraz jeden formularz klienta przechodzą bez ręcznej poprawy układu, a suma zgadza się co do grosza |
| **Hurtownie i opiekunowie** | 1B | karta hurtowni z opiekunem, warunkami i historią; jedno szukanie we wszystkich cennikach; 12 hurtowni na liście startowej | najlepsza cena zakupu w minutę | `Hurtownie` | `suppliers` * | na pytanie „gdzie to kupić?” odpowiada system, a nie pamięć jednej osoby; szukanie: na 30 prawdziwych zapytaniach właściwy produkt jest w pierwszej trójce co najmniej 27 razy (próg jest propozycją) |
| **Proforma i potwierdzenie zamówienia** | 1B | dokument z kodem QR do przelewu prosto z oferty | szybsza wpłata, mniej pomyłek | `Proforma` | `offers`, `bridge` |  |
| **Przetargi** | 4 | termin, lista dokumentów i wynik „startujemy albo nie” | żaden termin składania nie przepada | `Przetargi` | `tenders` * | wybór „startujemy albo nie” zapada jednego dnia, a żadna oferta nie odpada przez brak formalny |

## Sklep: lada w Rabce i Zakopanem

| Funkcja | Fala | Co robi | Po co firmie | Ekran | Klocek | Gotowe, gdy |
|---|---|---|---|---|---|---|
| **Sklep i serwis** | 5 | obsługa osób prywatnych w obu sklepach: propozycje, rezerwacje, odbiory, braki na półce, promocje i kody, przekazanie zmiany | sklep sprzedaje także po godzinach | `Sklep`, `SklepSerwis`, `Promocje`, `T-Sklep` | `retail` * |  |
| **Telefony i TV** | 4 | obecny panel ofert telefonów jako część systemu | jeden cennik w obu sklepach | `Telefony` | `phones` * (z repozytorium prokom-oferty) |  |
| **E-sklep** | 1E | zamówienia ze sklepu internetowego, gotowa wiadomość do handlowca, ceny, produkty, zwroty i zysk (szczegóły: `23-e-sklep.md`) | sklep prowadzi jedna osoba z jednego miejsca | `ES-*`, `T-ES-*` | `eshop` | osoba zastępująca prowadzi jeden dzień sklepu bez pomocy |
| **Allegro** | 1E; automatyczny odczyt w fali 4 | zamówienie z Allegro idzie tą samą drogą co ze sklepu: etap, wiadomość do handlowca, zysk | zysk z każdego zamówienia bez arkusza | `ES-Zamowienia`, `Allegro` | `eshop` | arkusz zamówień można skasować |
| **Sklep stacjonarny** | 5S | dzień sklepu, notatka jednym zdaniem, towar i braki, cenówki, dostawy, kasa, wyniki (szczegóły: `24-sklep-stacjonarny.md`) | sprzedawca niczego nie trzyma w głowie ani na kartkach | `Sklep`, `SS-*`, `T-SS-*` | `store` | pięć zadań bez pomocy, w tym notatka w 10 sekund |

## Realizacja: od zlecenia do faktury

| Funkcja | Fala | Co robi | Po co firmie | Ekran | Klocek | Gotowe, gdy |
|---|---|---|---|---|---|---|
| **Naprawy na karcie klienta** | 2 | status naprawy z prokomserwis.pl obok zakupów klienta (szczegóły: `08-integracje.md`) | cała historia klienta w jednym miejscu | `SklepSerwis`, `SK-Naprawa` | `bridge` (prokomserwis.pl) |  |
| **Zlecenia** | 3 | zlecenie z wygranej oferty: termin, lista kontrolna, protokół, teczka powykonawcza | nic nie umyka między ofertą a fakturą | `Zlecenia`, `Teren` | `workorders` * |  |
| **Zakupy** | 3 | jedna lista „do zamówienia” podzielona na hurtownie, ze statusem dostawy | zamówienia przed godziną hurtowni | `Zakupy` | `purchasing` * | każdy towar na zapleczu ma klienta i nikt nie pyta „dla kogo to?” |
| **Faktury zlecane Subiektowi** | 3 | zamówienie, zaliczka, wydanie i faktura jednym kliknięciem; wystawia je Subiekt (szczegóły: `08-integracje.md`) | jeden ekran, zero przepisywania | `Dokumenty` | `bridge` (Sfera) |  |
| **Kasy i odnowienia** | 3 | przeglądy kas, licencje i certyfikaty na liście i mapie; kilka kas w jednym wyjeździe | każdy termin klienta to sprzedaż | `Kasy` | `registers` * |  |
| **Umowy i abonamenty** | 3 | stały przychód co miesiąc i umowy, które się kończą; „Twój rok z PRO-KOM” dla stałych klientów | stały przychód pod kontrolą | `Umowy` | `contracts` * | żaden abonament nie wygasa po cichu i każdy ma fakturę w swoim miesiącu |
| **Opieka IT** | 3 | zgłoszenia, czas reakcji i czas zużyty na klienta wobec abonamentu | widać, która opieka się opłaca | `OpiekaIT`, `P-QR` | `helpdesk` * | żadne zgłoszenie nie żyje tylko w telefonie, a przy każdej umowie widać opłacalność |
| **Gwarancje i reklamacje** | 4 | co, do kogo wysłane i kiedy wróci | klient wie, gdzie jest jego sprzęt | `Gwarancje` | `warranty` * | nikt nie szuka paczki w mailach, a raport pokazuje dostawców z najdłuższym czekaniem |

## Pieniądze: zapłata i prawdziwy zysk

| Funkcja | Fala | Co robi | Po co firmie | Ekran | Klocek | Gotowe, gdy |
|---|---|---|---|---|---|---|
| **Należności** | 2 | lista z Subiekta, uprzejme przypomnienia, kod QR do przelewu, limit kupiecki | szybsza zapłata, mniejsze ryzyko | `Naleznosci` | `receivables` * |  |
| **Ceny zakupu z KSeF** | 2 | faktury zakupu z pozycjami czytane prosto z KSeF (szczegóły: `08-integracje.md`) | prawdziwy zysk bez przepisywania faktur | `KSeF` | `bridge` (KSeF) |  |
| **Faktury kosztowe** | 4 | faktura z maila, opis, zatwierdzenie, przekazanie księgowej | koszty pod kontrolą przed księgową | `Koszty` | `costs` * |  |

## Zespół: czas, zadania i wiedza

| Funkcja | Fala | Co robi | Po co firmie | Ekran | Klocek | Gotowe, gdy |
|---|---|---|---|---|---|---|
| **Czas pracy** | obok fal | start, przerwa i koniec jednym przyciskiem w telefonie; urlopy, potem premie | jedno narzędzie zamiast RCP online; czas od razu przy zleceniu | `CzasPracy`, `T-Czas` | `timeclock` * |  |
| **Projekty z akceptacją** | 1B | projekty i zadania z przyciskami: Akceptuję, Do poprawy, Pytanie | każda rzecz ma osobę i termin; koniec Asany | `Zadania` | `tasks` | akceptacja działa z telefonu, a każde otwarte zadanie ma osobę i termin albo leży w „Kiedyś” |
| **Tablica firmy** | 2 | ogłoszenia i ważne informacje dla zespołu | jedno miejsce na ogłoszenia | `Tablica` | `board` * |  |
| **Przydatne** | 2 | linki, filmy, artykuły i półka „Rozwój” z notatkami o sprzedaży | wiedza zespołu pod ręką | `Tablica` | `board` * |  |
| **Baza wiedzy** | od fali 2 | instrukcje i rozwiązania awarii | rozwiązanie znajduje się w minutę | `BazaWiedzy` | `kb` * | nowa osoba wykonuje fiskalizację kasy z instrukcji, bez dzwonienia do kolegi |
| **Zasoby firmy** | od fali 2 | auta (przegląd, ubezpieczenie, olej, opony, historia i koszty), narzędzia i sprzęt powierzony z potwierdzeniem odbioru, sprzęt zastępczy, domeny i certyfikaty | nic nie wygasa po cichu, wiadomo, kto co ma | `Zasoby`, `Auto`, `Powierzone`, `T-Sprzet` | `assets` * | nic nie wygasło bez wcześniejszego przypomnienia |

## Firma: obraz całości

| Funkcja | Fala | Co robi | Po co firmie | Ekran | Klocek | Gotowe, gdy |
|---|---|---|---|---|---|---|
| **Firma teraz** | 2 | kto nad czym pracuje, co czeka za długo i czyj jest ruch: nasz, klienta czy hurtowni | obraz firmy bez dopytywania | `FirmaTeraz` | `insights` * |  |
| **Sprzedaż i wyniki** | 2 | sprzedaż sklepów, wyniki linii, skuteczność ofert; raz w miesiącu trzy miejsca, w których firma traci | firma w liczbach, codziennie | `Wyniki` | `insights` * |  |
| **Asystent AI** | od fali 2 | sortuje pocztę, streszcza, przygotowuje szkice; potem czat firmowy (szczegóły: `10-ai-fundament.md`) | mniej pisania, szybsze odpowiedzi | `Asystent`, `Poczta` (streszczenie) | `ai_gateway`, `asystent/` |  |
| **Opinie** | od fali 2 | jedno pytanie po każdej zamkniętej sprawie, ta sama prośba do każdego klienta, bez nagrody | świeże opinie w Google | `Opinie` | `reviews` * |  |

## Strefy i ekrany publiczne

Strefy to ten sam system oczami klienta: te same dane, inne uprawnienia. Zasady są w `18-strefy.md`. Klient nigdy nie widzi cen zakupu, zysku ani nazw hurtowni.

| Część | Fala | Co robi | Ekran |
|---|---|---|---|
| Oferta z linku | 2 | klient otwiera ofertę bez logowania, akceptuje albo pyta | `P-Oferta` |
| Zgłoszenie z kodu QR | 3 | naklejka na sprzęcie, zgłoszenie bez logowania, od razu z urządzeniem i klientem | `P-QR` |
| Strefa Biznes: start i zgłoszenie | 3 (pilotaż), 4 (wszyscy) | stan sprzętu, zgłoszenie jednym dotknięciem, postęp bez telefonu | `Strefa`, `Telefon` |
| Strefa Biznes: opisz swoimi słowami | 3 i 4 | jedno pole zamiast formularza, zdjęcie, jasne „co dalej” | `SB-Opisz` |
| Strefa Biznes: sprzęt i terminy | 3 i 4 | stan, przeglądy, gwarancje, oferta przy urządzeniu | `SB-Sprzet` |
| Strefa Biznes: oferty | 3 i 4 | jedna propozycja, cena z VAT, akceptacja jednym przyciskiem | `SB-Oferta` |
| Strefa Biznes: dokumenty | 3 i 4 | faktury, protokoły, gwarancje, umowa; dostęp dla księgowej klienta | `SB-Dokumenty` |
| Strefa Biznes: zamówienia | 3 i 4 | „zamów ponownie” dla rzeczy kupowanych regularnie | `SB-Zamowienia` |
| Strefa Biznes: firma i osoby | 3 i 4 | osoby z dostępem, powiadomienia, zgody, pobranie danych | `SB-Firma` |
| Strefa Biznes: obietnica | 3 i 4 | obietnice i dowód ich dotrzymania u tego klienta | `SB-Obietnica` |
| Centrum Strefy | 3 i 4 | zaproszenia, aktywność firm, podgląd Strefy oczami klienta | `CentrumStrefy` |
| Strefa Klienta | 5 | rezerwacja i kod odbioru, zakupy i gwarancje, naprawa krok po kroku | `SK-Start`, `SK-Zakupy`, `SK-Naprawa`, `SK-Telefon` |
| Ustawienia | 1B | osoby i role, zatwierdzanie ofert i zastępstwo, obietnice czasu, połączenia z programami | `Ustawienia` |

## Stanowiska

Stanowisko składa ekran z funkcji powyżej. Nie jest nową funkcją i nie ma własnych danych.

| Stanowisko | Ekran | Z czego się składa | Fala |
|---|---|---|---|
| Montaż | `Montaze`, `T-Montaz` | Zlecenia, Kalendarz, sprzęt klienta, zdjęcia | 3 |
| Serwis | `Warsztat`, `Naprawa`, `SerwisPoczta`, `SzablonyNapraw`, `T-Warsztat`, `T-Naprawa`, `T-Odpowiedz` | praca na naprawach przez panel napraw (ADR 0017), odpowiedzi z szablonów, Zakupy; **bez własnych rekordów napraw** | 3 |
| Sklep | `Sklep`, `T-Sklep`, `T-SS-Start` | Sklep stacjonarny (5S), Sklep i serwis, Zakupy, Szybka oferta | 5S i 5 |
| Właściciel | `Wlasciciel`, `T-Szef` | Firma teraz, Sprzedaż i wyniki, Należności, zgody | 2 |
| Księgowość | `Ksiegowosc` | Ceny z KSeF, Faktury kosztowe, Czas pracy, Umowy | 4 |
| Nowa osoba | `PierwszyDzien` | lista pięciu kroków | 1B |

## Zasady, których funkcje nie mogą złamać

| Funkcja | Zasada | Skąd |
|---|---|---|
| Opinie | prośba po każdej zamkniętej sprawie, do każdego klienta tak samo; bez nagrody; nie wybieramy zadowolonych; pracownicy nie wystawiają opinii o firmie | [zasady Google dla opinii](https://support.google.com/contributionpolicy/answer/7400114?hl=pl), sprawdzone 27.12.2026 |
| Oferty, Strefy, wydruki | klient nigdy nie widzi ceny zakupu, zysku ani nazwy hurtowni | `07-oferty.md`, `18-strefy.md` |
| Zakupy, Hurtownie | system nigdy nie zamawia sam: zamówienie klika człowiek | `08-integracje.md` |
| Kasy | do bazy SeKaFi niczego nie zapisujemy | `08-integracje.md` |
| Asystent AI | przygotowuje, nie wysyła; nie ocenia ludzi; ma miesięczny limit kosztu | `10-ai-fundament.md` |
| Moje miejsce | notatki widzi tylko autor; pasek i wyszukiwarka innych osób ich nie zwracają; hasła klientów są w menedżerze haseł, nie tutaj | `16-otwarte-kwestie.md` K14 |
| Czas pracy | bez rozpoznawania twarzy i bez śledzenia lokalizacji | `prywatne/zrodla/moduly-i-innowacje.md`, `prywatne/zrodla/analiza-rynku-crm.md` |
| Wiadomości z ofertą i promocją | tylko do osób i firm, które wcześniej wyraziły zgodę; bez newslettera do wszystkich | `01-wizja-i-zakres.md`, `prywatne/zrodla/strefa-biznes-koncepcja.md`; [Prawo komunikacji elektronicznej, art. 398](https://www.prawo.pl/biznes/zgody-marketingowe-i-kontakty-handlowe-co-mowi-prawo-komunikacji-elektronicznej,530981.html) |

## Czego ten katalog nie zawiera

- Rozliczeń i cen etapów: to osobna sprawa między Krystianem a firmą.
- Marketingu i kampanii: materiały są poza repozytorium systemu, a moduł „Marketing i promocja” czeka w `90-pomysly-pozniej.md`.
- Zmian na stronach firmy: powstają w repozytorium stron. Tutaj powstaje tylko strona przyjmująca (punkt API dla formularzy, zgłoszenie z kodu QR, publiczne dane do „wyniku obietnic”).
