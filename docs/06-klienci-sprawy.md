# 06. Klienci, Sprawy, Zadania i Słowo, Szybki zapis, ekran Dziś

Pierwsza część fali 1A. Po niej system da się pokazać na prawdziwych danych: szef zapisuje sprawę w kilka sekund, zespół widzi, komu dziś pomóc, a karta klienta mówi, co mu obiecaliśmy.

## 1. Klienci (`apps/customers`)

### Co potrafi

- Karta firmy, osoby prywatnej i instytucji. Osoby kontaktowe, adresy, opiekun, linie, źródło, „kto polecił”.
- Dane firmy po NIP z GUS: nazwa, REGON, adres. NIP sprawdzamy sumą kontrolną przed zapytaniem.
- Wykrywanie podwójnych kart po NIP, telefonie, e-mailu i podobnej nazwie. Wynik to lista do decyzji, a nie blokada.
- Scalanie dwóch kart: sprawy, oferty, osoby i zdarzenia przechodzą na kartę docelową, stara karta zostaje jako scalona i przekierowuje.
- Zgody na kontakt osobno dla każdej osoby, kanału i celu, z datą, źródłem i wersją treści. Adres podany do wysłania oferty nie jest zgodą na reklamy. Cofnięcie zostawia wpis z datą, a nowa zgoda to nowy wpis. Cofnąć zgodę można także na karcie z archiwum. Zgoda dotyczy jednego numeru albo adresu: gdy osoba go zmieni, zgoda się kończy, a na nowy trzeba zapytać. Zapis zgody podaje numer albo adres, który był na ekranie; gdy osoba ma już inny, system odmawia. Gdy osoba cofnęła zgodę, starszej zgody nie da się wpisać także na nowy adres; koniec zgody po samej zmianie adresu to nie cofnięcie i tego nie blokuje. Wysyłka (fala późniejsza) sprawdza cofnięcie po adresie, bo ta sama osoba może być na dwóch kartach.
- Oś czasu z dziennika zdarzeń.
- Import z Subiekta przez program w firmie: kontrahenci trafiają do poczekalni, a potem na karty (krok 1.2).

### Reguły

| Reguła | Szczegóły |
|---|---|
| NIP | 10 cyfr, suma kontrolna; zapis bez kresek; ten sam NIP na dwóch kartach daje ostrzeżenie i pytanie „ta sama firma czy osobna jednostka?” |
| Płatnik | jednostka kupująca na NIP gminy wskazuje kartę płatnika |
| Telefon | zapis w formacie międzynarodowym, wyświetlanie po polsku: 883 200 151 |
| E-mail | małe litery, bez spacji |
| Opiekun | każda aktywna karta ma jednego opiekuna; karty z importu dostają opiekuna linii |
| Usunięcie | karty nie usuwamy; archiwizujemy albo scalamy |
| Widoczność | kartę widzi osoba, która ma włączoną choć jedną linię tego klienta; cudza karta wygląda jak nieistniejąca, także na liście podwójnych, w historii i jako „kto polecił”; kto nie widzi płatnika albo polecającego, ten go nie skasuje ani nie zastąpi: puste pole niczego nie zmienia, a inny klient w tym miejscu daje odmowę |
| Adres | da się go poprawić i usunąć; usuwa człowiek, a dziennik nigdy nie zapisuje treści adresu |
| Linie | karta ma co najmniej jedną; dodać można każdą, zabrać tylko swoją; nowy opiekun musi widzieć kartę, a zabranie linii nie może mu jej odebrać |
| Równoczesna zmiana | karta ma numer wersji; kto zapisuje starą kartę, osobę albo adres ze starego ekranu, dostaje odmowę, także gdy osoba albo adres przeszły w międzyczasie na inną kartę, a praca pierwszej osoby zostaje |
| Podwójne po nazwie | tylko firmy i instytucje; dwie osoby o tym samym nazwisku to zwykle dwie osoby |
| Scalanie | karta docelowa zachowuje swoje pola, puste uzupełnia z drugiej, a człowiek może wskazać, które pola wziąć z drugiej; linie się sumują; główną osobą zostaje osoba z karty docelowej |
| Cofnięcie scalenia | do następnej zmiany karty docelowej; potem nie wiadomo, czyja była ta zmiana. Cofa osoba, która widzi obie karty. Kilka scaleń cofa się od ostatniego. Karta mówi, które scalenie da się jeszcze cofnąć. Kopia starych danych znika, gdy nie można już cofać. Wcześniejsza odpowiedź „to różni klienci” nie przechodzi na połączoną kartę: o nową parę system pyta od nowa |
| Szukanie | po nazwie, NIP, telefonie i e-mailu; pytanie idzie w treści żądania, nie w adresie, żeby telefon klienta nie zostawał w logach |
| Dziennik zdarzeń | nazwy zmienionych pól, nigdy ich treść, bo dziennika nie da się wyczyścić; wyjątek: linie przed i po, żeby było wiadomo, kto komu otworzył kartę |
| Dane z Subiekta | pola prowadzone przez Subiekta (nazwa z faktury, NIP, adres siedziby) aktualizują się z importu; pola CRM (opiekun, osoby, notatki) nigdy nie są nadpisywane |

### Karta klienta (plansza `Klient`)

1. Na górze jedna linia: jak z nim rozmawiać i co mu obiecaliśmy. W fali 1A pokazujemy otwarte obietnice i najbliższy krok. Sprzęt, terminy i zaległości dojdą z modułami fal 2 i 3; do tego czasu tych pól nie ma na ekranie.
2. Historia: co się działo, od najnowszych, z powodem kontaktu.
3. Otwarte sprawy z następnym krokiem.
4. Osoby kontaktowe z telefonem do kliknięcia.
5. Oś czasu.
6. Dane firmy i zgody.

## 2. Sprawy (`apps/cases`)

Jedno słowo: sprawa. Zapytanie to pierwszy etap sprawy, a „szansa” to sprawa sprzedażowa. Nic nie trzeba przenosić między obiektami.

### Procesy startowe (dane, nie kod)

| Linia | Etapy | Bez czego nie przejdzie dalej |
|---|---|---|
| Biznes | zapytanie → kwalifikacja → oferta → negocjacje → wdrożenie → opieka | do oferty: NIP i potrzeba; do wdrożenia: akceptacja i termin |
| Instalacje | zapytanie → wizja lokalna → oferta → negocjacje → montaż → odbiór → serwis | do oferty: zdjęcia i notatka z wizji; do odbioru: podpisany protokół |
| Software | zapytanie → rozmowa → wycena → projekt → wdrożenie → utrzymanie | do wyceny: zakres na piśmie; do projektu: akceptacja i zaliczka |
| Sklepy | zapytanie → oferta → zamówienie → odbiór | do zamówienia: akceptacja oferty |

Etapy sprawdzamy przed startem na ostatniej wygranej sprawie każdej linii (`16-otwarte-kwestie.md`). Dlatego są danymi: zmiana etapu to zmiana rekordu, nie kodu. Warunki przejścia to nazwane reguły w domenie (`HAS_NIP`, `HAS_NEED`, `HAS_SITE_PHOTOS`…), które proces włącza przy etapie.

- NIP i potrzebę (opis sprawy) system widzi sam. Resztę potwierdza osoba w chwili zmiany etapu („klient zaakceptował”, „zaliczka wpłynęła”), a sprawa to pamięta. Gdy oferta, plik albo protokół powstają już w systemie, reguła zaczyna sprawdzać je sama. Agent i automat niczego nie potwierdzają. Zmiana klienta na innego i ponowne otwarcie sprawy kasują wcześniejsze potwierdzenia, a sprawa wraca do ostatniego etapu, na który bez nich mogłaby wejść. Dodanie klienta do sprawy bez klienta niczego nie kasuje.
- Przeskok o kilka etapów wymaga wszystkiego po drodze. Cofnięcie nie wymaga niczego, ale kasuje potwierdzenia, o które pytały opuszczone etapy: przy następnym przejściu system pyta o nie od nowa.
- Etapy startowe są tylko dla sprzedaży. Zgłoszenie, przetarg i reklamacja dostaną własne po decyzji (`16-otwarte-kwestie.md`); do tego czasu taka sprawa nie zapisze się.
- Etap końcowy znaczy: dalej jest już tylko zamknięcie.

### Kto dostaje nową sprawę (dane, nie kod)

Ustalone 28.12.2026:

| Linia | Kto widzi nowe sprawy | Gdy nieobecny |
|---|---|---|
| Biznes | szef i Krystian | drugi z nich |
| Instalacje | szef i Paweł | drugi z nich |
| Software | Krystian | szef |
| Serwis | Kuba | Krystian |
| Sklep w Rabce | Krystian i szef | drugi z nich |
| Sklep w Zakopanem | szef i Piotr | drugi z nich |

- Nowa sprawa trafia do obu osób linii. Opiekunem zostaje ta, która pierwsza kliknie „Biorę”. Otwarta sprawa ma potem dokładnie jednego opiekuna.
- Dopóki nikt jej nie weźmie, sprawa jest „do wzięcia” i widać ją u obu na ekranie Dziś z czasem do obiecanej odpowiedzi. To jedyny wyjątek od reguły „sprawa otwarta ma opiekuna”.
- „Biorę” ustawia od razu następny krok „Skontaktuj się z klientem” z terminem obiecanej odpowiedzi. Gdy dwie osoby klikną naraz, druga widzi, kto był pierwszy.
- Sprawa ma klienta, który ma jej linię na karcie. Inaczej osoba prowadząca sprawę nie widziałaby klienta. Klienta, którego osoba nie widzi (stracił linię), nie może ona podmienić ani usunąć ze sprawy. Po scaleniu kart sprawa dalej wskazuje swoją starą kartę, a system czyta kartę, która została: dzięki temu cofnięcie scalenia oddaje sprawę właściwej firmie.
- Karty z importu dostają osobę wpisaną w tabeli jako pierwsza.

Godziny firmy, które liczą się do obietnic: poniedziałek–piątek 9:00–17:00. Godziny sklepów do pokazania klientowi: Rabka poniedziałek–piątek 9:00–17:00 i sobota 9:00–14:00; Zakopane poniedziałek–piątek 10:00–16:30, sobota nieczynne.

### Reguły

- Sprawa otwarta ma zawsze opiekuna oraz następny krok z terminem (wyjątek: nowa sprawa „do wzięcia”). Zapis bez nich jest odrzucany z komunikatem, co uzupełnić.
- Zmiana etapu sprawdza warunki. Komunikat mówi, czego brakuje: „Dodaj NIP, żeby przejść do oferty”.
- Zamknięcie wymaga wyniku i powodu z krótkiej listy oraz, opcjonalnie, jednego zdania.
- Czas obiecanej odpowiedzi liczy się od chwili zgłoszenia, w godzinach pracy firmy: Biznes 60 minut pracy, Instalacje 24 godziny, Software 1 dzień roboczy. Wartości są w `Setting` (`cases.answer_minutes_…`), w minutach pracy. Dzień to 480 minut, czyli następny dzień roboczy o tej samej porze; tak liczymy też Instalacje i, do czasu decyzji, Sklepy. Pierwsza odpowiedź zapisuje się, gdy opiekun zaznaczy kontakt albo wyśle ofertę.
- Sprawę widzi osoba z dostępem do jej linii. Opiekuna zmienia opiekun, właściciel systemu albo osoba z prawem `cases.assign` (na start nikt poza właścicielem). Inne zmiany może zrobić każdy, kto widzi sprawę i ma prawo `cases.edit`: kolega na zastępstwie nie czeka na opiekuna.
- Zgłoszenie można wpisać najwyżej rok wstecz, a opis ma najwyżej 5000 znaków.
- Osoba, która widzi sprawy, widzi też nazwiska i linie wszystkich, którzy mogą je prowadzić: to zespół jednej firmy. Klient innej linii pokazuje się przy sprawie bez nazwy.
- Numer sprawy nadaje baza. Wzór: `S/2027/00123`, od 1 w każdym roku.
- Zamknięcie, ponowne otwarcie, „Biorę” i przekazanie robi tylko człowiek, a agent nie zapisuje też pierwszej odpowiedzi. Ponowne otwarcie z nowym opiekunem podlega tej samej regule co przekazanie. Otwarta ponownie sprawa dostaje nowy następny krok, a poprzedni wynik zostaje w dzienniku.

### Tablica i lista

Dwa równorzędne widoki tych samych danych: tablica etapów (przeciąganie zmienia etap i sprawdza warunki) i lista z filtrami. Oba pytają ten sam adres (`POST /api/v1/cases/search`), więc przy tych samych filtrach pokazują te same sprawy. Etapy, warunki i powody zamknięcia daje `GET /api/v1/cases/choices`.

- Linie mają różne etapy, więc przy „Wszystkie linie” każdy proces ma własną tablicę, jedna pod drugą. Proces bez spraw nie zajmuje miejsca.
- Filtry (linia, czyje, stan) i wybór widoku są w adresie strony: zostają po odświeżeniu i można je wysłać koledze. Szukanego tekstu w adresie nie ma, bo może być nazwiskiem.
- **Zapisane widoki:** układ i filtry da się zapisać pod własną nazwą (`GET`, `PUT` i `DELETE /api/v1/cases/views`). Są na koncie, więc działają na każdym urządzeniu, i widzi je tylko ich autor. Szukanego tekstu nie zapisujemy. Ta sama nazwa (bez względu na wielkość liter) zastępuje widok, a najwięcej jest 12 na osobę. To wygląd ekranu, nie czynność, więc nie ma wpisu w dzienniku.
- Przeciągnięta karta przechodzi od razu. Gdy serwer odmówi, wraca, a okno mówi, czego brakuje. Warunek, o którym wie tylko człowiek („klient zaakceptował ofertę”), potwierdza się w tym samym oknie.
- Przycisk „Przenieś” na karcie i w wierszu listy robi to samo co przeciąganie: dla klawiatury i telefonu.
- Sprawa do wzięcia ma przycisk „Biorę” i nie da się jej przenieść, dopóki nikt jej nie prowadzi.
- Serwer oddaje po 100 spraw. Dopóki są następne, ekran mówi, że to nie wszystkie, bo liczby przy etapach liczą tylko to, co widać.

### Karta sprawy

- Na górze to, co teraz zrobić: następny krok z terminem. Sprawa bez opiekuna pokazuje tam „Biorę”, a zamknięta wynik, powód i „Otwórz ponownie”.
- Pasek etapów robi to samo co tablica: kliknięcie zmienia etap, a odmowa mówi, czego brakuje.
- „Wygrana”, „Przegrana” i „Anuluj” otwierają okno z powodami tylko dla tego wyniku. Powód jest obowiązkowy, zdanie nie.
- „Klient dostał odpowiedź” zapisuje pierwszą odpowiedź w tej chwili i znika.
- Terminy wpisuje się na zegarze firmy, także gdy komputer jest ustawiony inaczej.
- Klient, którego osoba nie może zobaczyć, to „Nie widzisz tego klienta”, a okno poprawiania danych nie ma wtedy pola klienta. Zapis bez wskazania klienta nigdy go nie odpina: ani ukrytego, ani tego, przy którym ktoś kliknął „Zmień” i nikogo nie wybrał.
- Gdy ktoś inny zamknie sprawę w trakcie pisania, okno zostaje z wpisanym tekstem i mówi, co się stało.
- Przy ponownym otwarciu ten, kto może przekazywać sprawę, wybiera też opiekuna, bo poprzedni mógł odejść z firmy.
- Zadania, obietnice (na ekranie tak nazywa się Słowo) i komentarze są przy sprawie, gdy osoba ma prawo `tasks.view`. Bez niego karta działa dalej, tylko bez tej części.

## 3. Zadania, Słowo i komentarze (`apps/tasks`)

- **Zadanie**: kto, kiedy, czego dotyczy. Przy kliencie, sprawie, ofercie albo szkicu.
- **Słowo**: obietnica złożona klientowi. „Oddzwonię w środę” to Słowo z osobą i terminem. Dotrzymane, gdy ktoś oznaczy wykonanie przed terminem. Jeden mechanizm obsługuje czas odpowiedzi, telefon po zakupie i miarę „dotrzymane obietnice”. Nowy termin to nowe Słowo: starego się nie przesuwa, więc niedotrzymane zostaje widoczne. Spóźnione Słowo też można oznaczyć; znika z „Wymaga reakcji”, ale nie liczy się jako dotrzymane.
- **Komentarz** przy sprawie z @osobą. Wzmianka tworzy powiadomienie tylko dla osoby, która widzi sprawę; treść komentarza w nim się nie pojawia. Najwyżej 20 osób naraz. Komentarz pisze człowiek, nigdy agent. Komentarze czyta się po 50, od najnowszych; zadania i Słowa na jednej liście to najwyżej 200, najpierw otwarte. Agent może tylko dodać zadanie i widać, że dodał je agent; Słowa w niczyim imieniu nie daje.
- Zadania, Słowa i komentarze przy sprawie widzi każdy, kto widzi sprawę. Zadanie bez sprawy widzą tylko wykonawca i ten, kto je dodał, a Słowo bez sprawy ta osoba, która obiecała, i ta, która je zapisała. Gdy dotyczy klienta, muszą go nadal widzieć. Wykonawcą może zostać ktoś, kto widzi to, czego zadanie dotyczy.

### Lista zadań

- Ekran „Zadania” pokazuje tylko otwarte zadania tej osoby: „Na dziś” razem ze spóźnionymi, potem „Później”. Dzień kończy się o północy na zegarze firmy.
- Osobno są niedotrzymane obietnice tej osoby, dopóki ich nie oznaczy.
- Wiersz prowadzi do sprawy i klienta, jeśli je ma. „Popraw” zmienia treść, termin i osobę, także na karcie sprawy.
- Zadanie dodane z listy nie ma sprawy, może mieć klienta. Zadanie przy sprawie dodaje się na jej karcie.
- Projekty, „Czekam na”, „Kiedyś” i zadania zespołu: fala 1B.
- Do zadań bez sprawy ma dostęp także właściciel systemu, więc ekran nie obiecuje, że widzą je tylko dwie osoby.

### Przypomnienia w fali 1A

Do fali 2 to zwykłe funkcje reagujące na zdarzenia. Liczba dni jest w `Setting` (`tasks.call_after_offer_days`, `tasks.call_after_purchase_days`), a termin to koniec pracy firmy tego dnia; gdy dzień jest wolny, najbliższy roboczy. Liczba dni jest z chwili zdarzenia, a godziny pracy z chwili dodania przypomnienia. Przypomnienie dostaje opiekun sprawy, a gdy go nie ma albo odszedł przed jego dodaniem, właściciel systemu. Gdy opiekun odejdzie później, przypomnienie zostaje przy nim (`16`, S69). Silnik reguł ustawianych na ekranie powstaje w fali 2.

| Gdy | System |
|---|---|
| oferta zostaje oznaczona jako wysłana | dodaje zadanie „zadzwoń” po 2 dniach roboczych |
| do końca ważności oferty zostają 3 dni (`offers.ending_days`) | dodaje zadanie dla opiekuna na następny dzień roboczy, a gdy wypada on po końcu ważności, na dziś |
| sprawa jest zamykana jako przegrana | wymaga powodu |
| sprawa zostaje wygrana | dodaje Słowo „telefon po zakupie” po 14 dniach (propozycja; liczba dni w `Setting`) |
| mija termin obiecanej odpowiedzi | oznacza sprawę jako pilną na ekranie Dziś i powiadamia właścicieli systemu |
| mija termin Słowa | pokazuje je na ekranie Dziś u osoby, która obiecała |

Termin obiecanej odpowiedzi sprawdza harmonogram co 5 minut (`cases.miss_answer`). Każda sprawa daje jedno powiadomienie, także ta, której nikt jeszcze nie wziął. W powiadomieniu jest tylko numer sprawy. Gdy ktoś odpowie albo zamknie sprawę, zanim wiadomość wyjdzie, wiadomości nie ma. Nie ma jej też przy sprawie spóźnionej o ponad dobę ani zapisanej już po terminie, żeby zaległości nie zasypały innych ostrzeżeń; obie są na ekranie Dziś. Odnotowanie nie podnosi wersji sprawy, więc nikt nie traci tego, co właśnie wpisuje.

## 4. Szybki zapis (`apps/capture`)

Szef jest u klienta albo w drodze. Zapisuje sprawę w kilka sekund, a system pilnuje, żeby ją dokończyć.

1. Jeden przycisk „Szybko” w telefonie i „Nowa sprawa: …” w pasku u góry (`22-pasek.md`): tekst, zdjęcie, nagranie własnej notatki albo sam numer telefonu.
2. Zapis od razu. Żadne pole nie jest wymagane. Działa bez zasięgu: szkic czeka w kolejce na telefonie i wysyła się sam.
3. System rozpoznaje, co się da, bez AI: NIP uzupełnia dane z GUS, znany numer telefonu podpina klienta.
4. Szkic trafia na listę „Do uzupełnienia”. Widać, czego brakuje.
5. Autor kończy sam albo przekazuje: „Niech dokończy Kuba”.

Zasady:

- Szkic niczego nie wysyła i nie zamawia.
- Rozpoznane dane mają oznaczenie „sprawdź”. Zdjęcie i nagranie zostają obok do czasu potwierdzenia.
- Nagrywamy własną notatkę, nie rozmowę z klientem.
- Odczyt zdjęć i nagrań przez AI dochodzi dopiero po umowie powierzenia danych. Do tego czasu są załącznikami, a tekst pochodzi z dyktowania na klawiaturze telefonu.
- Przypomnienie tego samego dnia o godzinie ustawionej przez osobę, potem tylko w skrócie dnia (skrót wejdzie w fali 2; do tego czasu szkic czeka na liście „Do uzupełnienia”). „Klient czeka dziś” przypomina wcześniej. Szkic starszy niż 3 dni widzą właściciele systemu.
- Nic nie kasuje się samo. Odrzucenie szkicu wymaga powodu, a odrzucony szkic zostaje w bazie.
- Szkic widzi autor, ten, kto ma go dokończyć, i właściciel systemu. Kto oddał dalej cudzy szkic, już go nie widzi. Szybki zapis ma prawo `capture.use`; na start mają je handlowiec i serwisant.
- Identyfikator z urządzenia to klucz idempotencji czynności `capture.save`. Ten sam szkic wysłany drugi raz zwraca pierwszy wynik; ten sam identyfikator z inną treścią jest odrzucany.
- Szkic z kolejki pamięta chwilę napisania. Gdy zegar telefonu się myli (przyszłość albo ponad 60 dni wstecz), system bierze chwilę zapisu, a szkicu nie odrzuca. Trzy dni liczą się od napisania.
- Numer telefonu zapisuje się tak, jak ktoś go wpisał, także z błędem. Telefony i NIP-y system znajduje w numerze i w tekście przy każdym odczycie; nie zapisuje ich przy szkicu. Rozpoznaje tylko zwykłe układy cyfr (np. `600 000 000`, `18 000 00 00`, `123-456-32-18`) i nie skleja numeru z liczbą obok: „600 000 00” i „3 kamery” to nie telefon. Klientów z tym numerem podaje tylko tych, których osoba może widzieć, i nigdy nie wybiera za człowieka.
- Zapis jest oknem nad każdym ekranem, a nie osobnym adresem: bez zasięgu przeglądarka nie otworzyłaby następnej strony. Okno zamknięte przez pomyłkę pamięta tekst do końca wizyty w panelu.
- Każdy zapis najpierw trafia do pamięci przeglądarki (IndexedDB), a dopiero potem na serwer. Znika stamtąd, gdy serwer potwierdzi tekst i wszystkie zdjęcia. Wysyła się sam: po wejściu do panelu, po powrocie sieci i co minutę. Przerwane wysyłanie zaczyna od tego, co jeszcze nie doszło.
- Najpierw idą teksty, potem zdjęcia, bo zdjęcie przy słabym zasięgu trwa minutami. Kłopot z jednym zapisem albo zdjęciem nie zatrzymuje następnych.
- Kolejka należy do osoby. Panel nie pokaże i nie wyśle zapisu kogoś innego, kto pracował na tym samym urządzeniu. Każdy zapis niesie identyfikator autora, więc gdy w międzyczasie zaloguje się ktoś inny, serwer odmówi (`draft_of_other_person`), a zapis poczeka na autora.
- Wysyłanie w tle, także odświeżenie listy po nim, nie przedłuża sesji. Pracą jest samo kliknięcie „Zapisz”. Gdy się skończy, panel prosi o ponowne logowanie, a przed wylogowaniem mówi, ile zapisów zostanie na urządzeniu.
- Zapis, którego serwer nie przyjął, zostaje na liście z powodem. Można spróbować jeszcze raz albo usunąć go z urządzenia, po potwierdzeniu. Zły format i za duży plik panel odrzuca od razu, w oknie.
- Gdy przeglądarka nie pozwala nic zachować, panel prosi, żeby nie zamykać strony, dopóki zapis się nie wyśle. Okna prywatnego nie da się rozpoznać: tam pamięć działa, ale znika razem z oknem.
- Zdjęcie z telefonu może dojść także po zamknięciu szkicu, bo czekało w kolejce. Zostaje przy szkicu, tekst zamkniętego szkicu już się nie zmienia.
- Odrzucić można tylko tę wersję, którą się widzi. Gdy ktoś właśnie coś dopisał, system każe wczytać szkic ponownie.
- Dokończenie (`capture.finish`) zakłada klienta, sprawę (także razem z nowym klientem) albo zadanie. Robią to czynności tych klocków, z ich prawami i wpisami w dzienniku, a wszystko dzieje się razem albo wcale. Szkic pamięta, w co się zmienił.
- Okno „Dokończ” pokazuje obok pola cały tekst i zdjęcia szkicu, a przy rozpoznanym numerze i NIP pisze „sprawdź”. Klienta zawsze wskazuje człowiek. Zmiana rodzaju albo klienta nie kasuje tego, co już wpisane. Zadanie i klient nie mają opisu, więc okno mówi, że reszta tekstu tam nie przejdzie (S88).
- Sprawa ze szkicu liczy czas odpowiedzi od napisania szkicu, a nie od jego dokończenia.
- Szkic nie założy niczego w klocku, który jest dla osoby wyłączony. Szkic starszy niż rok może zostać klientem albo zadaniem, ale nie sprawą: czas odpowiedzi liczy się od napisania, a tak dawnej daty zgłoszenia sprawy nie przyjmują.
- Przypomnienie przychodzi raz, do osoby, która ma szkic: tego dnia, w którym szkic do niej trafił, o jej godzinie (na start 16:00). Po tej godzinie: następnego dnia roboczego. „Klient czeka dziś” przypomina po godzinie od zapisania, a gdy godzina osoby jest wcześniej, to o niej. Zmiana godziny działa od następnego szkicu.
- Kto przejął szkic, dostaje własne przypomnienie. Zaznaczenie „klient czeka dziś” przypomina jeszcze raz. Odznaczenie i inne poprawki niczego nie przesuwają.
- Przypomnienie to czynność automatu (`capture.remind`), którą harmonogram uruchamia co 5 minut. W powiadomieniu nie ma treści szkicu ani danych klienta.
- Szkic dostanie tylko osoba, która może go otworzyć: ma prawo, linię i włączony klocek.
- „Czego brakuje” to dwie rzeczy: czego klient chce (sam numer to nie potrzeba) i jak się z nim skontaktować.
- Przekazanie wysyła powiadomienie bez treści szkicu. Gdy szkic poszedł w tym czasie dalej albo został zamknięty, powiadomienia nie ma.
- NIP rozpoznaje na razie tylko klienta, którego już mamy. Dane z GUS dojdą razem z krokiem 1.2.

Gotowe, gdy szef zapisuje nową sprawę w mniej niż 15 sekund, a żaden szkic nie znika bez decyzji.

## 5. Ekran Dziś (`apps/today`)

Klocek tylko do odczytu: składa widok z zapytań klocków `cases`, `tasks` i `capture`.

- Pokazuje, komu i w czym trzeba dziś pomóc. Nie pokazuje sprzedaży ani zysku.
- Układ: jedna karta najpilniejszej sprawy z licznikiem i gotową wiadomością, najwyżej cztery kafle, reszta w liście. Kolejność to pilność (`17-wyglad.md` §6).
- Pasek „Wymaga reakcji” jest stały i nie da się go ukryć: sprawy po terminie odpowiedzi, przeterminowane Słowa, szkice „klient czeka dziś”. Własne spóźnione zadanie albo następny krok jest na górze kolejki, ale paska nie zapala, bo nie czeka na nie klient.
- Gdy wszystko jest załatwione, ekran to mówi i pokazuje jutro i niczego nie wymyśla na siłę.
- Każdy widzi swoje sprawy, a do tego sprawy swoich linii, których nikt jeszcze nie wziął: pomaga ten, kto pierwszy. Właściciel systemu może przełączyć widok na osobę albo całą firmę.
- W widoku całej firmy właściciel ma listę „Sprawy bez czynnego opiekuna”: opiekun odszedł albo stracił linię. System sam ich nie przepisuje.
- W widoku jednej osoby właściciel widzi tylko to, co jest jej. Sprawy niczyje są w jego własnym widoku i w widoku firmy. Osoba, która odeszła, nie ma swojego dnia: jej rzeczy są w widoku firmy.
- Kto bierze sprawę, dostaje jako pierwszy krok odpowiedź w obiecanym czasie. To jeden termin, więc wzięcie nie zmienia pilności. Po odpowiedzi ten krok zostaje, dopóki ktoś nie ustali następnego.
- „Dziś” kończy się na jutrze, czyli na końcu następnego dnia roboczego: w piątek widać też weekend i poniedziałek.
- „Zrobione dziś” to zadania i Słowa, które dana osoba dziś zakończyła, i dziś zamknięte sprawy, które prowadzi (także gdy zamknął je kto inny).
- Na telefonie serwisanta: jedna sprawa i jeden duży przycisk, który zmienia się z etapem (plansza `Teren`). W fali 1A przycisk zmienia etap sprawy i oznacza wykonanie zadania; wynik wizyty z protokołem wchodzi ze Zleceniami w fali 3.

- Przycisk przy rzeczy zależy od tego, na czym stoi: „Biorę”, „Klient dostał odpowiedź”, „Dalej: następny etap”, „Zrobione”, „Dotrzymane” albo „Dokończ”. Ostatni etap nie ma „Dalej”: sprawę zamyka się na jej karcie.
- Gotowa wiadomość jest tylko tam, gdzie to klient czeka na nas. To ogólny tekst do poprawienia i skopiowania. Nie ma w nim tytułu sprawy ani treści obietnicy, bo to nasze notatki, a panel niczego nie wysyła. Termin naszego następnego kroku nigdy nie staje się w niej obietnicą odpowiedzi.
- Otwarty ekran sam sprawdza nowe rzeczy co 2 minuty. Nie przedłuża to sesji i nie zabiera wiadomości, którą ktoś właśnie pisze.
- Kto ma ekran Dziś, widzi go zamiast startu, także na pierwszym miejscu paska telefonu.

Pilność liczy domena (`apps/today/domain/urgency.py`), a ekran tylko układa.

## 6. Czego w tej części nie ma

Poczty, połączeń, należności, sprzętu klienta, umów, limitu kupieckiego, Strefy, kalendarza zespołu, silnika reguł na ekranie, odczytu zdjęć przez AI. Wchodzą w falach 2 i 3. Pola i przyciski tych funkcji nie pojawiają się na ekranach jako wyszarzone.
