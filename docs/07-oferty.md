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

- **Produkt**: nazwa, EAN, symbol producenta, marka, kategoria, parametry, stawka VAT, jednostka. Powstaje przy pierwszym użyciu w ofercie albo z importu. Zdjęcie dojdzie razem z plikiem katalogu startowego.
- **Katalog startowy** pochodzi z prokombiznes.pl (464 pozycje ze zdjęciami i parametrami). Import z pliku przygotowanego przez Krystiana (`16-otwarte-kwestie.md`) wysyła zalogowana osoba z prawem `catalog.edit`. Każda pozycja ma numer z pliku (`key`), więc ten sam plik wczytany drugi raz niczego nie dodaje ani nie nadpisuje poprawek ludzi. Import jest całością: gdy choć jeden wiersz jest zły, nic się nie zapisuje, a odpowiedź wymienia złe wiersze (`"2:unknown_vat_rate"`). Parametr o nazwie „cena zakupu”, „hurtownia”, „koszt”, „marża” też jest błędem, bo parametry widzi każdy.
- **Cena zakupu** ma zawsze datę i źródło. Nie nadpisujemy: nowa cena to nowy wpis. Na dany dzień obowiązuje najnowsza, która już się zaczęła i jeszcze się nie skończyła; z dwóch z jednego dnia ta wpisana później. Którą liczymy dziś, mówi odpowiedź API, a nie ekran. Cenę zakupu wpisuje tylko człowiek. W ofercie widać, z kiedy jest cena, i ostrzeżenie, gdy jest starsza niż próg z ustawień.
- **Cennik usług**: montaż, konfiguracja, dojazd, godzina pracy, fiskalizacja, szkolenie. Każda pozycja ma cenę netto, koszt firmy, przewidywany czas i linię (pusta: wszystkie linie). Stawki ustawia właściciel systemu; do tego czasu dane startowe mają znacznik „przykładowa”. Pierwsza stawka obowiązuje od dnia dodania usługi. Zmiana stawki to nowy wpis z dniem, od którego obowiązuje, najwcześniej od dziś. Ekran `/cennik` pokazuje stawki na dziś, a o późniejszej mówi zaraz po zapisie. Okno poprawiania trzyma dane z chwili otwarcia: gdy ktoś w tym czasie zmienił usługę, zapis jest odrzucony, dopóki osoba nie wczyta aktualnych danych.
- **Zestaw** łączy towar z pracą: „telefon z ochroną”, „laptop do biura”, „kasa na start”.
- EAN normalizujemy do GTIN-13 z cyfrą kontrolną. EAN nie jest unikalnym kluczem. Numer z błędem zapisuje się tak, jak ktoś go wpisał, i jest oznaczony na liście `/katalog` i na karcie produktu.

Prawa:

| Prawo | Co daje | Kto ma |
|---|---|---|
| `catalog.view` | produkty, cennik i zestawy, bez cen zakupu i kosztów | handlowiec, sklep |
| `catalog.edit` | dodawanie i zmiana produktów i zestawów, import | handlowiec |
| `catalog.view_cost` | ceny zakupu z hurtownią i koszt firmy w cenniku; razem z `catalog.edit` wpisanie ceny zakupu | handlowiec albo przełącznik „ceny zakupu” osoby |
| `catalog.set_rates` | usługi i stawki | tylko właściciel systemu |

Osoba bez `catalog.view_cost` dostaje odpowiedź bez tych pól, a nie z pustymi. Ceny zakupu, kosztu i nazwy hurtowni nie ma też w dzienniku zdarzeń.

## 3. Pieniądze w ofercie (`apps/offers/domain/pricing.py`)

Liczy tylko serwer. Wszystkie przypadki są w `shared/test-vectors/money-*.jsonl`. Pokrycie tego pliku testami: 100% gałęzi.

### Pozycja

Dane wejściowe: ilość (do 3 miejsc), stawka VAT, cena jednostkowa wpisana jako netto albo brutto, rabat w procentach, cena zakupu netto za sztukę (może jej nie być).

1. Cena po rabacie: `cena × (1 − rabat/100)`, zaokrąglona do grosza.
2. Cena w postaci oferty (netto albo brutto), zaokrąglona do grosza.
3. Wartość pozycji: `cena × ilość`, zaokrąglona do grosza.

Każda pozycja ma cenę netto i brutto za sztukę po rabacie. Sumy liczymy z ceny w postaci oferty; druga służy tylko do czytania. Każde działanie zaokrągla się raz, na końcu. Rabat liczymy od ceny, którą ktoś wpisał. Ujemna cena, ilość zero i rabat powyżej 100% są odrzucane. Stawki „0”, „zw” i „np” to osobne wiersze podsumowania.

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
- W ofercie liczonej od brutto wartość netto pozycji to jej wartość brutto podzielona przez `1 + stawka`. Suma takich wartości może się różnić o kilka groszy od netto w podsumowaniu, dlatego na ekranie właściciela nazywa się „sprzedaż pozycji ze znanym kosztem”; klient widzi tylko podsumowanie.
- Zysk oferty = suma zysków pozycji.
- **Marża** = zysk / sprzedaż netto. **Narzut** = zysk / zakup netto. Na ekranie zawsze z nazwą.
- Cena z zakupu: narzut `m` daje `zakup × (1 + m/100)`, marża `m` daje `zakup / (1 − m/100)`. Zakup 100 zł: narzut 10% to 110,00 zł, marża 10% to 111,11 zł.
- Pozycja towarowa bez ceny zakupu ma zysk nieznany. Oferta pokazuje wtedy „zysk niepełny” i liczbę takich pozycji, a gdy żadna pozycja nie ma kosztu, zysk całej oferty jest nieznany, a nie zerowy. Zakup w innej walucie przeliczamy na walutę oferty przed liczeniem. Marża liczy się wtedy z pozycji, które mają koszt.
- Zysk pokazujemy netto. To odejście od panelu telefonów, gdzie był brutto (`16-otwarte-kwestie.md`).

### Oferta z biura przechodzi przez właściciela

Pełna oferta czeka na zatwierdzenie właściciela systemu, niezależnie od kwoty, zysku i rabatu (ADR 0016). Progów nie ma. Szybka oferta przy ladzie wychodzi od razu (§6). Wycen napraw właściciel nie zatwierdza, ma ich podgląd (`08-integracje.md` §6).

| Zasada | Jak działa |
|---|---|
| Zatwierdzana jest wersja | decyzja dotyczy konkretnej wersji z jej sumami; każda późniejsza zmiana pozycji, ceny, rabatu, ważności albo warunków unieważnia ją i oferta wraca do właściciela z zaznaczoną różnicą |
| Bez decyzji nic nie wychodzi | API odrzuca wysyłkę, publiczny link i czysty PDF; wydruk roboczy ma napis „Projekt”. Jedyny wyjątek opisuje „Wysłanie bez szefa” niżej |
| Właściciel widzi wszystko | oferty na każdym etapie, z zakupem, zyskiem, rozmową i historią zmian, także szkice i szybkie oferty |
| Decyzje | „Zatwierdź i wyślij”, „Tylko zatwierdź”, „Do poprawy” z uwagą, „Popraw sam”, „Dołącz do pracy” |
| Oferta samego właściciela | wysyła ją od razu; zdarzenie zapisuje, że zatwierdził ją autor |
| Zastępstwo | właściciel klika „Nie ma mnie” i podaje datę powrotu; zatwierdza wtedy wskazana osoba (na start Krystian). Po powrocie właściciel widzi listę zatwierdzonych ofert |

Jak to działa w systemie:

- Do właściciela idzie tylko oferta, którą dałoby się wysłać: otwarta sprawa z tym samym klientem, ważność, wystawca, pozycja z ceną w każdym wariancie. Nikt nie zatwierdza na darmo.
- Unieważnia zmiana pozycji, ceny, rabatu, ważności, warunków, tekstów strony, wystawcy, kosztu i klienta. Nie unieważnia zmiana notatki wewnętrznej ani zaznaczenie, że cenę zakupu ktoś dziś sprawdził. System zapisuje, co się zmieniło.
- Dopóki oferta jest u właściciela, pisze w niej tylko on albo zastępca („Popraw sam”). Zespół może ją cofnąć.
- „Zatwierdź i wyślij” zatwierdza, oznacza jako wysłaną i, gdy osoba poda maila, wysyła go klientowi z PDF i linkiem (§5). Bez maila oferta idzie do klienta inną drogą, np. na papierze.
- Zastępstwo zaczyna się w dniu ustawienia i obejmuje cały ostatni dzień, najwyżej 60 dni. Zastępca zatwierdza oferty swoich linii. Zatwierdza osobnym kliknięciem, także własną ofertę, bo właściciel czyta potem te decyzje. Każdy z prawem `offers.approve` może zastępstwo zakończyć.
- Wskazanie zastępcy oddaje prawo zatwierdzania, więc wymaga świeżego potwierdzenia tożsamości, a wiadomość dostają zastępca i wszyscy właściciele, także ten, który je ustawił. Zakończenie potwierdzenia nie wymaga, bo tylko odbiera prawo. Zastępstwo przestaje działać także wtedy, gdy osoba, która je ustawiła, straci konto albo prawo `offers.approve`.
- **Jedne drzwi.** Oferta wychodzi do klienta czterema drogami: oznaczenie jako wysłana, publiczny link, czysty PDF i mail. Wszystkie pytają jedną funkcję, `require_ready_for_customer` w `apps/offers/application/leaving.py`. Link powstaje dopiero dla wysłanej wersji, więc nie zacznie nagle pokazywać innej ceny ani innego klienta. Pilnuje tego `backend/tests/security/test_offer_leaving.py`.

### Wysłanie bez szefa

Gdy właściciel nie odpowiada, a klient czeka, osoba z prawem `offers.send_unapproved` (na start tylko Krystian) może wysłać ofertę bez zatwierdzenia.

- Powód jest obowiązkowy: „Szef w trasie”, „Nie odbiera”, „Klient czeka”, „Ustalone telefonicznie” albo własny tekst.
- Właściciel dostaje w tej samej chwili powiadomienie z ofertą, powodem i godziną. Oferta zostaje na liście „Wysłane bez Ciebie”, dopóki nie oznaczy jej jako widzianej.
- Wpis w dzienniku jest trwały. To osobny rodzaj decyzji, a nie zatwierdzenie.
- Drogą „bez szefa” wychodzi tylko oferta, która czeka na decyzję. Czekające pytanie dostaje decyzję `BYPASSED`, a wysłanie osobny wpis `UnapprovedSend`.
- Powiadomienie podaje numer, osobę, godzinę i powód z listy. Własne słowa zostają przy ofercie, bo mogą nazywać klienta.
- Z listy „Wysłane bez Ciebie” zdejmuje ofertę osoba z prawem `offers.approve`, ale nigdy ta, która ją wysłała.
- Prawo działa w każdej chwili. Pięć minut przed terminem system sam proponuje ten krok.
- **System nigdy nie wysyła sam.** Właściciel może właśnie poprawiać cenę, a błędnej oferty nie da się cofnąć ze skrzynki klienta.

### Czas do decyzji

Każda oferta ma termin „klient czeka do”: z obietnicy linii albo wpisany ręcznie, gdy klient podał godzinę. Termin i pozostały czas widać u właściciela, u prowadzącego i na liście ofert.

| Kiedy | Właściciel | Krystian |
|---|---|---|
| od razu | powiadomienie z terminem | widzi, kiedy właściciel otworzył ofertę |
| w połowie czasu | przypomnienie | bez wiadomości |
| 15 minut przed terminem | pilne przypomnienie | „Czas się kończy, szef jeszcze nie zdecydował” |
| 5 minut przed terminem | „Krystian może wysłać bez Ciebie” | „Szef nie zdążył” z przyciskiem wysłania |
| po terminie | przypomnienie co 30 minut pracy | oferta na górze ekranu Dziś, na czerwono |

- Liczymy w godzinach pracy firmy, chyba że klient podał konkretną godzinę.
- Termin na start to obiecany czas odpowiedzi w sprawie. Gdy klient dostał już pierwszą odpowiedź, liczymy obietnicę linii od teraz. Przy nowej wersji zawsze od teraz, bo pierwsza obietnica dotyczyła pierwszej oferty. Szybka oferta terminu nie ma. Godzinę podaną przez klienta wpisuje się ręcznie (najwyżej 90 dni naprzód). Gdy oferta jest u właściciela, zmienia ją tylko prowadzący albo osoba, która zatwierdza. To nie jest zapis oferty, więc nie przeszkadza właścicielowi, który właśnie decyduje, a licznik rusza od nowa.
- Czas liczy się od oddania oferty właścicielowi. Połowa odpada, gdy wypadałaby razem z „15 minut przed” albo po nim. Każdy krok system mówi raz. Gdy wiadomość „Szef nie zdążył” wypadła (oferta oddana po terminie, przerwa w pracy systemu), osoba z prawem wysłania bez szefa dostaje ją z pierwszym przypomnieniem po terminie. O ofercie w zamkniętej sprawie nie przypomina.
- Gdy przy wysłaniu do właściciela zostało mniej niż 15 minut, kroki, które minęły, łączą się w jedno powiadomienie.
- Wartości 15 i 5 minut są w Ustawieniach (`offers.decision_soon_minutes`, `offers.decision_last_minutes`).
- Kroki liczy `domain/countdown.py`. Dwie funkcje w `application/schedule.py` zapisują zdarzenia i nigdy nie wysyłają oferty: `remind_due` (co minutę: decyzje i zatwierdzone, a niewysłane) i `watch_validity` (co rano: kończąca się ważność i wygasanie). Uruchamia je serwer (`apps/offers/tasks.py`): pierwszą co minutę, drugą co godzinę od 7 do 17, żeby serwer wyłączony rano nadrobił zaległości. Gdy klocek Oferty jest wyłączony dla firmy, nie robią nic, także wtedy, gdy jedna osoba ma go na próbę (`16`, S121).
- Powiadomienia (`application/reactions.py`) dostaje: o decyzji każdy z prawem zatwierdzania i zastępca, o końcu czasu także osoba z prawem wysłania bez szefa, o wyniku i o tym, że ktoś inny wysłał ofertę, prowadzący (a gdy go nie ma, osoba, która oddała ofertę), o cofniętym zatwierdzeniu prowadzący i osoba, która zatwierdziła, o „Biorę” właściciele, o oddaniu prowadzenia osoba, której je oddano, także gdy wiadomość dochodzi z opóźnieniem. Nikt nie dostaje wiadomości o tym, co sam zrobił, a to samo zdarzenie doręczone dwa razy pokazuje się raz.
- Powiadomienie podaje numer oferty i godzinę. Bez kwot, bez klienta i bez treści uwag.
- O zatwierdzonej ofercie, której nikt nie wysłał, system przypomina raz, po godzinie pracy, i tylko w otwartej sprawie.
- Trzy dni przed końcem ważności (`offers.ending_days`) opiekun sprawy dostaje zadanie. Raz dla każdej wersji, nie dla sprawy zamkniętej i nie dla oferty, która od początku miała tak krótką ważność.
- W Wynikach widać typowy czas decyzji, liczbę ofert zatwierdzonych na czas i wysłanych bez szefa. Te liczby widzą tylko właściciel i Krystian.

Ostrzeżenia dla wystawcy przed wysłaniem do właściciela: cena poniżej zakupu (cena netto za sztukę po rabacie, od jednego grosza różnicy), brak ceny zakupu, stara cena zakupu. Koszt usługi z Cennika obowiązuje do zmiany, więc nie jest „stary”. Właściciel widzi je przy decyzji. Osoba bez prawa `offers.view_cost` nigdy nie dowiaduje się, że cena jest poniżej zakupu: ani na ekranie, ani w podglądzie, ani w błędzie, ani w powiadomieniu. Takie ostrzeżenie porównuje wpisaną cenę z kosztem, więc jeden produkt dodany wiele razy z różnymi cenami zdradza zakup co do grosza. Dostaje tylko dwa ostrzeżenia, które od ceny nie zależą: brak ceny zakupu i stara cena zakupu. I to dopiero wtedy, gdy oferta jest u właściciela (zastępca, który może ją wtedy poprawiać, po zatwierdzeniu) albo już zatwierdzona (`16`, S64). Nowe ostrzeżenie jest dla takiej osoby ukryte, dopóki ktoś nie dopisze go do `TELLS_NO_COST` w `domain/pricing.py`.

### Dwie osoby nad jedną ofertą

- Oferta ma jedną osobę prowadzącą i dowolną liczbę pomagających. Na liście zawsze widać, kto prowadzi. Nowe zapytanie bierze się przyciskiem „Biorę”, a właściciel dostaje wiadomość, kto się nim zajął.
- Prowadzi osoba, która założyła ofertę, chyba że zostawiła ją do wzięcia (`is_to_take`). Prowadzenie oddaje prowadzący albo osoba z prawem zatwierdzania, tylko komuś, kto pracuje z ofertami tej linii; poprzedni prowadzący zostaje pomagającym. Prowadzący, którego konto jest wyłączone albo który nie pracuje już z ofertami tej linii, liczy się jak nieobecny: jego ofertę można wziąć jak wolną. Rola nie zmienia praw: pozycje może zmieniać każdy z linii.
- Zapis jest osobny dla każdej pozycji i wymaga zgodnego `version` tej pozycji. Gdy ktoś był szybszy, odpowiedź 409 niesie obie wartości (`current_line` i `written_line`), a ekran pyta, którą zostawić. Zdjęta pozycja to też konflikt, z pustym `current_line`. Dopisanie pozycji do wariantu, którego już nie ma (ktoś zapisał w tym czasie całą ofertę), także daje 409 z aktualną ofertą. Nic nie znika po cichu.
- Zapis pozycji przelicza sumy całej oferty i podbija jej `version`. Zapis całej treści (układ, teksty, kolejność) z ekranu sprzed tej zmiany jest więc odmową. Każdy zapis przechodzi przez te same zabezpieczenia: oferta u szefa, unieważnienie zatwierdzenia, zamrożona wersja (`application/drafts.py`).
- Ekran odświeża się co kilka sekund i pokazuje, kto jest w ofercie i którą pozycję zmienia (obecność dochodzi z ekranem w kroku 1.17). Bez WebSocketów: osobny kanał dochodzi dopiero, gdy to nie wystarczy.
- Rozmowa o ofercie jest wewnętrzna i nigdy nie trafia do klienta. Czyta ją każdy, kto widzi ofertę, także bez prawa do kosztów, więc cen zakupu się w niej nie pisze (`16`, S113). Wpis może dotyczyć jednej pozycji.
- Gdy oferta jest u właściciela, zespół jej nie edytuje. Cofnąć ją do poprawy może prowadzący albo osoba, która zatwierdza, a gdy nikt nie prowadzi, każdy z linii.

### Etapy i komunikaty

| Etap | Czyj ruch | Zespół widzi | Właściciel dostaje | Klient widzi |
|---|---|---|---|---|
| do wzięcia | osoby z linii | „Nowe zapytanie” i czas do obiecanej odpowiedzi | to samo | „Mamy Twoje zapytanie” |
| w przygotowaniu | prowadzący | kto prowadzi, kto pomaga | kto wziął ofertę | „Przygotowujemy ofertę” i imię opiekuna |
| u szefa | właściciel | „Czeka na szefa”, a po otwarciu „Szef ją czyta” | powiadomienie z licznikiem i przypomnienia według „Czas do decyzji” | bez zmian |
| do poprawy | prowadzący | uwagę właściciela | potwierdzenie odesłania | bez zmian |
| do wysłania | prowadzący | „Zatwierdzona, wyślij”, przypomnienie po godzinie | „Zatwierdzona, jeszcze niewysłana” | bez zmian |
| u klienta | klient | otwarcia oferty i kiedy zadzwonić | to samo w skrócie dnia | oferta z datą ważności |
| przyjęta | realizacja | „Klient bierze, zaplanuj termin” | wynik i zysk | podziękowanie i następny krok |
| przegrana albo wygasła | nikt | prośba o powód | powód w skrócie tygodnia | „Oferta straciła ważność” |

## 4. Oferta, wersje, stany (`apps/offers`)

```
szkic ──▶ u szefa ──▶ zatwierdzona ──▶ wysłana ──▶ zaakceptowana
  ▲          │              │              │  ├──▶ odrzucona
  ├──────────┘ do poprawy   │              │  └──▶ wygasła
  ├─────────────────────────┘ zmiana po zatwierdzeniu
  └── nowa wersja ◀────────────────────────┘
```

- Z „u szefa” do „wysłana” prowadzi także droga „bez szefa”: tylko z prawem `offers.send_unapproved` i z powodem.
- Wersja wysłana jest zamrożona razem z sumami i plikiem PDF. Zmiana tworzy nową wersję w stanie „szkic”, a stara zostaje w historii.
- Zamrożenia pilnuje także baza (wyzwalacze na wersji, wariantach i pozycjach). Po wysłaniu nie wolno zmienić żadnego pola wersji. To, co dzieje się później (stan, przyjęty wariant, słowa klienta przy odmowie), należy do oferty. Plik PDF ma dlatego osobną tabelę (`OfferPdf`).
- Oferta zawsze należy do sprawy: z niej bierze klienta i linię. W zamkniętej sprawie oferta nie powstanie. Szybka oferta przy ladzie ma sprawę bez klienta.
- Numer należy do oferty, nie do wersji. Nadaje go baza przy zapisie, licznik jest osobny dla linii i miesiąca (miesiąc na zegarze firmy). Wzór jest ustawieniem `offers.number_pattern`, na start `BIZ/2027/01/014` (`{line}/{year}/{month}/{number}`; linie: BIZ, INS, SOF, SKL). Ustawienie nie przyjmie wzoru bez któregoś z czterech miejsc ani bez znaku `/`, `.`, `_` albo `-` między nimi, bo numery mogłyby się powtórzyć.
- Wszystko, co czyta klient, należy do wersji: pozycje, wystawca, sposób liczenia, ważność. Dzięki temu nowa wersja nie zmienia starej. Wystawcą jest na początku osoba, która założyła ofertę.
- Ważność liczymy w dniach kalendarzowych, razem z ostatnim dniem: na start 14 dni (`offers.valid_days_full`), a dla szybkiej oferty 7 (`offers.valid_days_quick`). Telefony mają mieć 7 dni; do czasu decyzji (`16`, S101) wpisuje się to ręcznie. Po ostatnim dniu oferty nie da się już wysłać ani przyjąć, a czynność `offers.expire` oznacza ją jako wygasłą. Uruchamia ją rano `watch_validity`.
- Wysłać można ofertę z otwartej sprawy, w której każdy wariant ma choć jedną pozycję z ceną. Pełna oferta potrzebuje do tego zgody właściciela (§3), szybka nie. Oznacza ją jako wysłaną każdy z prawem `offers.send`. Gdy robi to osoba z prawem `offers.approve`, samo wysłanie jest zgodą.
- Gdy sprawa ma innego klienta niż oferta, wysłanie jest odmową (409, `offer_customer_changed`): najpierw ktoś zapisuje szkic dla nowego klienta. Tak samo „Klient bierze”: sprawy nie wygra się ofertą, którą dostał ktoś inny. Wyjątek: oferta wysłana bez klienta (lada), a kartę klienta ktoś założył później. Wysłana wersja pamięta klienta, który ją dostał, i kto ją wysłał.
- Wystawca musi mieć prawo do ofert tej linii także w chwili wysłania.
- Nową wersję zakłada się z oferty wysłanej, odrzuconej albo wygasłej. Bierze całą treść poprzedniej, z kosztami i ich datami, i dostaje nową ważność. Gdy dawny wystawca nie ma już prawa do tych ofert, wystawcą zostaje osoba, która zakłada wersję. Gdy sprawa ma już innego klienta, wersja jest dla niego i traci to samo, co kopia: wstęp, notatki i pozycje tekstowe.
- Akceptację w fali 1A zaznacza człowiek („Klient bierze”). Przy porównaniu wskazuje wariant. Akceptacja z linku wchodzi w fali 2.
- Zaakceptowana oferta oznacza sprawę jako wygraną (z powodem z listy, jak przy każdym zamknięciu) i zapisuje zdarzenie `offer.accepted`. Jedno bez drugiego nie powstaje. Zlecenie powstanie z niego w fali 3.
- Odrzucenie zapisuje jedno zdanie, co powiedział klient, i nie zamyka sprawy: można przygotować nową wersję.
- Kopia trafia do innej sprawy, z własnym numerem. Zostają pozycje, warunki i koszty. Wstęp, notatki wewnętrzne i pozycje tekstowe się nie kopiują, bo mogą nazywać poprzedniego klienta, a sposób liczenia wybiera nowy klient.
- Pole „tańsze wyjście” (`cheaper_way`): jedno zdanie, gdy klientowi wystarczy naprawa albo rozbudowa. Widoczne na ofercie dla klienta, jeśli wystawca włączy blok `CHEAPER_WAY`; na początku jest wyłączony.

### Prawa

| Prawo | Co daje | Kto ma |
|---|---|---|
| `offers.view` | oferty swoich linii | handlowiec |
| `offers.edit` | zakładanie i przygotowanie ofert w sprawach swoich linii | handlowiec |
| `offers.send` | oznaczenie oferty jako wysłanej | handlowiec |
| `offers.approve` | zatwierdzanie ofert i wskazanie zastępcy | tylko właściciel systemu; zastępca w dniach zastępstwa |
| `offers.send_unapproved` | wysłanie czekającej oferty bez szefa, z powodem | tylko właściciel systemu, do decyzji (`16`, K22) |
| `offers.view_cost` | zakup, hurtownia, notatka wewnętrzna, ostrzeżenia, zysk, marża i narzut | handlowiec albo przełącznik „ceny zakupu” osoby |

Czynności na ofertach robi tylko człowiek, bo ustalają cenę albo mówią coś klientowi. Wyjątkiem jest oznaczenie wygasłej i przypomnienie o decyzji: mówią tylko to, co wynika z zegara.

### Pisanie oferty

- Zapis obejmuje całą treść szkicu naraz i liczy sumy. Podgląd liczy tym samym kodem i niczego nie zapisuje. Ekran sam niczego nie liczy.
- Zapis podaje `version` oferty z ekranu. Gdy ktoś zapisał wcześniej, drugi zapis jest odmową (409) i nic nie nadpisuje, a odpowiedź niesie w `current` to, co jest teraz zapisane.
- Nowa pozycja z katalogu bierze nazwę, jednostkę, stawkę VAT, parametry, a usługa także opis i cenę z Cennika. To, co ktoś wpisał, ma pierwszeństwo. Od zapisu pozycja żyje sama: zmiana w katalogu jej nie rusza.
- Koszt kopiuje się z katalogu zawsze, także gdy pozycję dodaje osoba bez prawa do kosztów: ona go nie widzi, a właściciel zna zysk. Nazwa hurtowni się nie kopiuje, wpisuje ją osoba z prawem. Zakup w innej walucie kopiuje się jako nieznany (`16`, S103).
- Osoba bez `offers.view_cost` dostaje odpowiedź bez pól kosztu, ostrzeżeń i zysku (nie ma ich wcale, a nie są puste; dwa ostrzeżenia, które nie zależą od ceny, opisuje §3), także w podglądzie i przy konflikcie, a jej zapis zostawia je bez zmian. Podanie kosztu bez prawa jest odmową. Koszt nie zmienia też żadnego błędu: gdy zysk nie mieści się w bazie, jest nieznany, bo błąd pozwalałby odgadnąć zakup ilością.
- Klient oferty nie zmienia się sam, gdy ktoś zmieni klienta sprawy. Karta mówi o tym (`customer_changed`), a zapis przenosi ofertę na klienta sprawy tylko wtedy, gdy osoba wyraźnie to zaznaczy (`takes_customer_of_case`). Zapisuje wtedy treść, którą ma na ekranie, więc widzi wstęp przed zmianą. Połączone karty to nadal ten sam klient.
- Ważność to najwyżej rok od dnia zapisu.
- Ekran odsyła koszt przy każdym zapisie, więc ta sama kwota nie odświeża daty zakupu. Odświeża ją zaznaczenie „sprawdzone dziś” (`is_checked`) albo inna kwota.
- Cena zakupu jest stara po `offers.fresh_cost_days` dniach (na start 30).

### Układy

| Układ | Co pokazuje |
|---|---|
| zestaw z sumą | pozycje jednego rozwiązania i suma |
| porównanie wariantów | do trzech wariantów obok siebie, każdy ze swoją sumą; bez sumy łącznej |

### Bloki szablonu

Wstęp, pozycje, podsumowanie, warunki (termin, płatność, dostawa), jak zamówić, dane zamawiającego, kontakt do wystawcy. Każdy poza pozycjami da się wyłączyć. Barwy linii wybierają się same.

## 5. PDF i treść maila

- PDF powstaje z HTML: port `PdfRenderer`, adapter WeasyPrint (ADR 0018), w testach atrapa. Szablon ma barwy marki (`17-wyglad.md`) i krój Geist. Silnik nie otwiera żadnego adresu ani pliku poza tym krojem.
- `GET /offers/{id}/versions/{numer}/pdf` daje czysty wydruk, tylko gdy tę wersję wolno wysłać: zatwierdzona, z aktualnym klientem i w terminie ważności. Po zmianie znowu odmawia (`offer_not_approved`). Szybka oferta nie czeka na zgodę. `…/draft-pdf` daje wydruk z napisem „Projekt” i jest dla zespołu.
- Wysłana wersja dostaje swój plik zaraz po wysłaniu (reakcja `offers.print_sent`). Powstaje raz i baza nie pozwala go zmienić, więc za rok pobierzesz ten sam plik. Gdy wydruk się nie uda, system próbuje ponownie, coraz rzadziej, a inne oferty na niego nie czekają. Zanim plik powstanie, wydruk robi się na żądanie. Mail niesie ten zapisany plik; link pokazuje stronę, bez pliku.
- Na żądanie robią się najwyżej dwa wydruki naraz, trzecia osoba próbuje za chwilę (429). Oferta na ponad około sto stron nie da się wydrukować (`offer_too_long_to_print`).
- Kto nie widzi klienta na ekranie, dostaje wydruk bez jego danych.
- To, co czyta klient, ma jeden kształt: `CustomerPage` (`application/page.py`). Z niego biorą dane wydruk, podgląd z linku i mail. Pełna lista jego pól jest w teście (`tests/security/test_offer_page.py`), więc nowe pole wymaga świadomej zgody. Ten sam test sprawdza, że gotowy tekst nie zawiera ceny zakupu, zysku, marży, narzutu, hurtowni, notatek ani uwag z karty klienta.
- Klient dostaje stronę ze swoimi danymi (`page_for_customer`). Pracownik, który nie widzi karty klienta, dostaje ją bez nich (`page_for_staff`).
- Wydruk (`application/printout.py`) to jedna strona HTML: blok wyłączony w ofercie znika, porównanie pokazuje sumy wariantów obok siebie, a cena i wartość pozycji są w tym sposobie liczenia, w którym jest oferta (netto albo brutto). Podsumowanie zawsze podaje netto, VAT i kwotę do zapłaty. Oferta przed zatwierdzeniem ma w poprzek napis „Projekt”.
- Barwy: `BIZNES` niebieskie, `SKLEPY` błękitne, `INSTALACJE` i `SOFTWARE` zielone (`16`, S120).
- Przy wysłaniu wersja zapamiętuje nazwisko wystawcy oraz nazwę, NIP i adres siedziby klienta. Zmiana na karcie nie zmienia tego, co klient dostał. Nazwa, adres, telefon i e-mail naszej firmy pochodzą z ustawień (`offers.company_*`) i są zawsze aktualne, żeby stara oferta nie odsyłała pod nieczynny numer. Telefon i e-mail w ustawieniach to zawsze jeden numer i jeden adres, bo klient w nie klika. Puste na start (`16`, S119).
- **Link dla klienta** (`application/links.py`): adres `/oferta/<token>`, 256 losowych bitów, jeden na wersję, otwiera tylko tę wersję. Powstaje przy wysłaniu. `POST /offers/{id}/versions/{numer}/link` podaje go jeszcze raz i zostawia ślad w dzienniku. Ten sam link jest w kodzie QR na czystym PDF, a jego pobranie śladu nie zostawia (`16`, S126). Kto nie widzi klienta, linku nie dostanie.
- Link działa do końca ostatniego dnia ważności oferty. Potem API odpowiada 410 z datą, telefonem i e-mailem firmy, bez treści oferty (`16`, S127). Po odrzuceniu tak samo, tylko bez daty: odmowa zamyka na stałe wszystkie linki, które ten klient dostał do tej oferty (`OfferLink.closed_at`), więc nowa wersja ich nie otworzy. Przyjętą ofertę klient dalej czyta, z podziękowaniem (`is_accepted`).
- W bazie jest skrót tokenu i token zaszyfrowany kluczem serwera, żeby dało się pokazać ten sam link drugi raz. Sama kopia bazy nie otwiera ofert.
- Publiczne API to `GET /api/public/v1/offer` z tokenem w nagłówku `X-Offer-Token`, bo adresy trafiają do logów. Oddaje `CustomerPage` bez NIP-u i adresu klienta; są tylko na PDF. Po 30 złych tokenach z jednego adresu w kwadrans kolejne złe dostają 429.
- Gdy ten sam klient dostał nowszą wersję, stary link o tym mówi, także po swoim terminie.
- Strona `/oferta/<token>` (`frontend/src/features/strefa/offer`) składa się na serwerze: to on pyta publiczne API, bez ciasteczek, więc przeglądarka klienta nie woła API wcale. Pokazuje ofertę w barwach linii, kwotę razem z VAT, termin i telefon. Gdy link nie pokaże oferty (po terminie, po odrzuceniu, zły link, za dużo prób, awaria), strona mówi dlaczego i do kogo zadzwonić. Ma nagłówki `no-referrer` i `noindex`.
- Telefon na stronie jest z ustawień firmy, a gdy go tam nie ma, zapasowy z `frontend/src/shared/company.ts`.
- Kod QR na wydruku wysłanej wersji prowadzi pod ten sam link. Zatwierdzona, ale niewysłana oferta jeszcze go nie ma. W fali 1A to tylko podgląd, bez przycisku „Akceptuję”.
- **Mail do klienta** (`application/mailing.py`): `GET /offers/{id}/versions/{numer}/mail` daje na start temat, treść z szablonu linii (ustawienia `offers.mail_text_*`) i adres głównej osoby. Osoba poprawia, co chce, i klika. Wysłanie jest czynnością `human_only` i wymaga wysłanej wersji w terminie, której klient nie odmówił i po której nie dostał nowszej: osobno (`POST` pod tym samym adresem, także drugi raz) albo razem z wysłaniem oferty (pole `mail`).
- Szablon bierze dane tylko z `CustomerPage`: numer, ważność, wystawcę i nazwę firmy. Blok wyłączony w ofercie znika też z maila.
- Mail wychodzi chwilę później (reakcja `offers.send_mail`), z zapisanym plikiem PDF i linkiem. Link dopisuje system przy wysyłaniu, więc w bazie go nie ma, a wklejony ręcznie wycina. Odpowiedź klienta trafia do wystawcy (`16`, S130), a gdy oferta go nie pokazuje albo nie ma on już konta, na adres firmy z ustawień.
- **Tuż przed wysłaniem system pyta jeszcze raz:** czy oferta jest nadal aktualna, czy klocek jest włączony i czy osoba, która kliknęła, nadal może wysyłać. Jeśli nie, mail nie wychodzi.
- Gdy poczta nie działa, system próbuje przez dwie godziny, a potem mówi osobie, która wysyłała, że mail nie doszedł. Gdy serwer odmówi na stałe, mówi od razu. Gdy serwer zamilknie z listem w ręku, system nie ponawia, żeby klient nie dostał kilku kopii, tylko prosi, żeby zapytać klienta. Podwójny mail zdarzy się tylko wtedy, gdy nasz serwer padnie między oddaniem listu a zapisem. Powód trzyma `OfferMail.failed_because`.
- „Wysłany” znaczy: przyjął go nasz serwer poczty. Literówka w adresie może wrócić dopiero jako zwrotka (`16`, K7), więc ekran nie mówi „doręczony”.
- Jedna osoba może zlecić 20 maili na godzinę i 60 na dobę. Zapis `OfferMail` trzyma adres, treść i wynik, a dziennik zdarzeń tylko jego identyfikator.
- Port `Mailer`, adapter SMTP, jedna skrzynka z ustawień serwera (`MAIL_*`). Dopóki jej nie ma (`16`, K7), API mówi `may_send: false`, a wystawca kopiuje treść i link do swojej poczty. Pełna poczta wchodzi w fali 2.

## 6. Szybka oferta przy ladzie

Klient stoi w sklepie, a po około dwóch minutach ma ofertę na papierze albo w mailu. Jeden ekran, bez przechodzenia między zakładkami, na komputerze, tablecie i telefonie. To ten sam moduł co pełna oferta: numer, zysk, ostrzeżenia i statystyki są wspólne.

1. **Produkt**: nazwa, model albo skan kodu kreskowego. Szukanie w katalogu. Brakujący produkt wpisuje się ręcznie.
2. **Cena**: podpowiedź z ceny zakupu i startowej marży z Ustawień (podpowiedź, nie próg), zaokrąglona w górę do pełnych złotych brutto. Zysk widoczny tylko dla zespołu.
3. **Dodatki**: pasujące usługi i zestawy jednym kliknięciem.
4. **Klient**: nic przy samym wydruku, e-mail przy wysyłce, NIP przy firmie (resztę uzupełnia GUS).
5. **Gotowe**: Drukuj, Wyślij PDF albo Pokaż kod QR. Oferta wychodzi od razu, bez zatwierdzenia.

Właściciel widzi szybką ofertę na swojej liście w chwili wydania, z zyskiem i nazwiskiem sprzedawcy. Cena poniżej zakupu wymaga potwierdzenia sprzedawcy i jest u właściciela zaznaczona. „Rozwiń” zamienia szybką ofertę w pełną: od tej chwili obowiązuje zatwierdzenie.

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
