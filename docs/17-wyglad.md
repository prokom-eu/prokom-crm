# 17. Wygląd

Spokojny ekran, na którym kolor ma tylko najważniejsza rzecz. Najpilniejsza sprawa jest na górze i ma gotowy następny ruch. Każdy ustawia wygląd pod siebie, a system pilnuje czytelności. Ten dokument zastępuje wcześniejszy język wizualny (kreska ze szczytami). Powód: ADR 0013.

Wzór: 177 plansz w `prywatne/ekrany/premium/` (`zrzuty/`, `zrodla/`, `motyw.js`, `tokens.css`). Plansze to szkic układu i zachowania. **Nie kopiuj z nich kodu**: style są w znacznikach, a logika jest pokazowa. Przenosisz wartości, układ i zachowanie do własnych komponentów. Plansze dodane 28.12.2026 (oferty przez właściciela, zasoby, naprawy i wiadomości) Krystian dogrywa do tego katalogu osobną paczką. Gdy jakiejś brakuje, zatrzymaj ekran i zapytaj.

## 1. Cztery zasady

1. **Jeden mocny element na ekran.** Kolorowa karta (`hero`) jest jedna: to, co trzeba zrobić teraz. Reszta to jasne karty.
2. **Szkło tylko w warstwie nawigacji:** pasek u góry, menu telefonu, nagłówek Stref. Karty z treścią mają prawie pełne tło, a okna nad treścią pełne. Tekst na rozmytym tle traci czytelność.
3. **Kolory stanów nie zależą od motywu.** Dobrze, uwaga i pilne wyglądają tak samo przy każdym kolorze, zawsze z ikoną albo słowem.
4. **Bez ozdób.** Żadnych gór, fal ani obrazków w tle. Wykres i licznik pokazują dane.

## 2. Tokeny

Jeden plik: `frontend/src/shared/ui/tokens.css`. Nazwy po angielsku (ADR 0008). Komponent nie zawiera koloru, kroju ani promienia wpisanego ręcznie: pilnuje tego reguła lint `design/no-raw-values`. Klasy Tailwinda z kolorami, promieniami i wielkościami spoza tokenów nie istnieją.

| Token | Jasny (zespół) | Ciemny (zespół) |
|---|---|---|
| `--accent` | `#2E8B3D` | `#3d934b` |
| `--primary` | `#287835` | `#287835` |
| `--primary-deep` | `#1c5425` | `#1c5425` |
| `--primary-2` | `#097c79` | `#097c79` |
| `--primary-text` | `#22682e` | `#afd2b5` |
| `--primary-soft` | `#e4f0e6` | `#203f2b` |
| `--bg` | `#f8fbf8` | `#09100e` |
| `--ink` | `#12161B` | `#F5F7F9` |
| `--ink-muted` | `#3A434D` | `#C9D0D8` |
| `--hairline` | `rgba(18,22,27,.1)` | `rgba(255,255,255,.14)` |
| `--card` | `rgba(255,255,255,.9)` | `rgba(26,30,35,.88)` |
| `--field` | `#FFFFFF` | `#101317` |
| `--field-line` | `#878F98` | `#737D88` |
| `--track` | `#ECEEF1` | `#2B3037` |
| `--neutral` | `rgba(18,22,27,.075)` | `rgba(255,255,255,.13)` |
| `--glass` | `rgba(255,255,255,0.46)` | `rgba(24,28,33,0.42)` |
| `--glass-filter` | `blur(30px) saturate(185%)` | `blur(30px) saturate(185%)` |
| `--glass-rim` | `rgba(255,255,255,.95)` | `rgba(255,255,255,.28)` |
| `--shadow` | `rgba(18,28,40,.22)` | `rgba(0,0,0,.6)` |
| `--selected` | `rgba(255,255,255,.88)` | `rgba(255,255,255,.1)` |
| `--panel` | `#FFFFFF` | `#15191E` |
| `--slab` | `#12251b` | `#132a1c` |
| `--slab-2` | `#0c4a4b` | `#0c4f50` |
| `--ok-bg` | `#DCF3E1` | `#16351F` |
| `--ok-text` | `#17602B` | `#96E6AB` |
| `--warn-bg` | `#FFF0CC` | `#3D2D06` |
| `--warn-text` | `#7A4700` | `#FFD583` |
| `--danger-bg` | `#FDE5E2` | `#471A16` |
| `--danger-text` | `#A1241A` | `#FFB4AB` |

Plik ma też tokeny pomocnicze: poświata i szyna menu (`--glow`, `--rail`, `--rail-2`), krawędź karty (`--card-rim`), przyciemnienie pod oknem (`--scrim`), treść na kolorowej karcie (`--on-primary`, `--on-primary-muted`, `--on-color-*`) i barwy logo (`--logo-letters`, `--logo-line`). Jasną i ciemną wartość trzyma jeden wpis `light-dark()`, a wybiera ją `color-scheme`, więc „jak w systemie” działa bez skryptu.

Pełny zestaw dla trzech marek (`team`, `business`, `client`) w obu trybach: `prywatne/ekrany/premium/tokens.css`.

- Pary do sprawdzenia testem kontrastu (co najmniej 4,5:1): `ink` i `ink-muted` na `card`, `bg` i `panel`; `primary-text` na `primary-soft`; biały na `primary` i `primary-2`; każdy `*-text` na swoim `*-bg`.
- **Krój:** Geist (licencja OFL, plik zmienny z polskimi znakami). Pliki w repozytorium przez `next/font/local`, bez pobierania z zewnątrz. Grubości: 500 tekst, 650 nazwy, 700 nagłówki i przyciski.
- **Wielkości:** tekst 16 px, drobny 14,5–15 px (nigdy mniej niż 13 px, tylko podpisy przy ikonach), pola formularza od 16 px, tytuł ekranu `clamp(34px, 3.4vw, 54px)` z odstępem liter -0,035 em. Cyfry w tabelach i licznikach równej szerokości.
- **Promienie:** karta 28, przycisk pełny, pole 16, ikona 13 px. Wszystkie mnożone przez `--radius-scale`.
- **Odstępy:** siatka 4 px; między kartami 18 px, w karcie 22–24 px.
- **Cel dotyku:** co najmniej 44 px, także w tabelach.
- **Ruch:** `cubic-bezier(.23,1,.32,1)`; naciśnięcie 100 ms i `scale(.97)`; otwarcie okna 160–180 ms od przycisku, który je otworzył; pasek z klawiatury bez animacji. Przy `prefers-reduced-motion` zostaje sama zmiana koloru i przezroczystości. `:hover` tylko przy `(hover: hover) and (pointer: fine)`.
- **Mniej przezroczystości:** przy `prefers-reduced-transparency` i `prefers-contrast: more` szkło zmienia się w pełne tło.
- Logo zostaje nietknięte.

## 3. Osobisty wygląd

Ustawienia są po stronie serwera, przy koncie, i idą za osobą na każde urządzenie. Serwer wpisuje je do `<html>` jako atrybuty (`data-brand`, `data-theme`, `data-palette`, `data-text`, `data-radius`, `data-menu`), więc strona nie mruga przy wejściu. Ustawienia wyglądu nie są w `localStorage`.

- API: `GET` i `PUT /api/v1/me/preferences` (`core/preferences`), tylko własne konto. `PUT` zmienia tylko podane pola, więc telefon nie cofa tego, co wybrano na komputerze. Nieznane pole albo wartość: błąd 400 i nic się nie zmienia.
- Zmiana działa od razu, a zapis idzie w tle. Gdy serwer go nie przyjmie, wygląd wraca do poprzedniego i ekran o tym mówi.
- Zestaw przychodzi ze swoim trybem: Zmierzch i Północ ciemny, pozostałe jasny. Tryb można potem zmienić osobno.
- Zmiana wyglądu nie jest czynnością i nie zostawia wpisu w dzienniku: dotyczy tylko ekranu tej osoby.
- Gdy API nie odpowiada, strona pokazuje zwykły wygląd, a nie błąd, i przeglądarka dopytuje sama.

| Ustawienie | Wartości | Krok |
|---|---|---|
| tryb | jasny, ciemny, jak w systemie | 0.6 |
| gotowy zestaw | Las (domyślny), Ocean, Zmierzch, Bursztyn, Grafit, Północ | 0.6 |
| wielkość tekstu | zwykła, większa, największa | 0.6 |
| menu | szerokość 280–520 px albo same ikony | 0.6 |
| dowolny kolor główny i drugi, tło, rodzaj i przezroczystość szkła, krój, narożniki, kolor i położenie menu, własna kolejność i ukrywanie stron | jak na planszy `Wyglad` | 1B |
| kafle na ekranie Dziś i w Strefie | dodaj, usuń, przesuń, rozmiar | 1B |

Dowolny kolor przechodzi przez funkcję, która przyciemnia go albo rozjaśnia, aż para osiągnie 4,5:1 (wzór: `barwy()` w `motyw.js`). Test: 200 losowych kolorów w obu trybach, zero par poniżej progu.

## 4. Powłoki

### Panel zespołu

- **Menu** na pełną wysokość okna: wąska szyna obszarów i biały panel stron. Aktywny obszar łączy się z panelem. W panelu: strony obszaru z liczbami, a gdy okno jest wysokie, najbliższe terminy, zespół teraz i ostatnio otwarte. Na dole podpowiedź i czas pracy.
- Szerokość zmienia widoczny uchwyt na krawędzi (mysz, strzałki, dwa kliknięcia przywracają 340 px). Poniżej 1240 px zostaje szyna, a panel wysuwa się po kliknięciu. Poniżej 760 px menu przechodzi na dół ekranu.
- Skróty: Ctrl K otwiera pasek, Ctrl B zwija menu, Alt i cyfra zmienia obszar.
- **Pasek u góry:** `22-pasek.md`.
- Zwinięte menu i okno węższe niż 1240 px działają tak samo: klik w obszar albo Alt z cyfrą wysuwa panel nad treść, a Escape, klik obok, wyjście klawiaturą albo wybór strony go chowa. Rozwija je też przycisk na szynie, bo bez modułów nie ma na niej obszarów. Ctrl B nie działa w polu z tekstem.
- Gdy osoba nie ma żadnego modułu, menu mówi dlaczego i pokazuje start, „Moje konto” i „Wygląd”. Te trzy ekrany nie zależą od modułów.
- Pozycję menu daje rejestr modułów (`05-rdzen.md` §6). Pozycja bez modułu albo bez prawa nie istnieje w odpowiedzi API, a nie tylko na ekranie.

Obszary pełnego menu: Dziś, Sprzedaż, Sklep, Realizacja, Pieniądze, Zespół, Firma. Nieużywany obszar się nie pokazuje: w fali 1A widać Dziś i Sprzedaż.

### Stanowiska

Stanowisko to układ menu i ekran startowy, a nie uprawnienie. Uprawnienia pilnuje serwer (`05-rdzen.md` §2): ukryta pozycja nie jest zabezpieczeniem.

| Stanowisko | Ekran startowy | Obszary |
|---|---|---|
| biuro | `Main` | wszystkie włączone |
| właściciel | `Wlasciciel` | Firma, Sprzedaż, Pieniądze, Zespół |
| montaż | `Montaze` | Dziś, Realizacja, Zespół |
| serwis | `Warsztat` | Dziś, Realizacja, Zespół |
| sklep | `Sklep` | Dziś, Sprzedaż, Zespół |
| księgowość | `Ksiegowosc` | Pieniądze, Zespół |

W fali 1A stanowisko wybiera układ z ekranów, które już istnieją (krok 1.19). Osoba z kilkoma stanowiskami dostaje sumę obszarów.

### Telefon

Cztery zakładki (Dziś, Klienci, Rozmowy, Więcej) i osobny okrągły przycisk szybkiego zapisu (od kroku 1.8). Do czasu, gdy będą te ekrany: Start, dwa pierwsze ekrany z menu osoby i Więcej, a przycisk zapisu jest w środku. Kto nie ma Szybkiego zapisu, nie widzi przycisku. Pasek i „Uwaga” są na górze jako dwa przyciski. `viewport-fit=cover`, marginesy z `env(safe-area-inset-*)`, wysokość w `dvh`, `theme-color` czytany z tła strony, więc zgadza się z trybem i zestawem.

Panel da się dodać do ekranu telefonu (`frontend/public/panel.webmanifest`): otwiera się jak aplikacja, bez paska przeglądarki. Znak to „P” z logo z linią, w środkowych 80%, bo Android przycina ikony. Jak to zrobić, mówi ekran „Więcej”. iPhone trzyma taką aplikację osobno od Safari: trzeba się w niej zalogować, a zapisy czekające w Safari do niej nie przejdą, więc najpierw mają się wysłać. Android z Chrome dzieli z przeglądarką logowanie i zapisy. Manifest nie ma skrótów, bo jest jeden dla wszystkich, a skrót dostałaby też osoba bez prawa do ekranu. Strefa klienta nie ma manifestu. Bez zasięgu otwarty panel działa, a zamknięty się nie wczyta (S86).

### Strefy i wejście

Strefa Biznes jest niebieska, Strefa Klienta błękitna, wspólne logowanie bez dopisku „Biznes”. Ekrany kont: `18-strefy.md` §7.

## 5. Komponenty

Baza: shadcn/ui kopiowane do `src/shared/ui` i podpięte pod tokeny. Lista startowa kroku 0.6: przycisk (główny, zwykły, na kolorze), pole, przełącznik, wybór z kilku, karta, karta główna, znacznik stanu, liczba z podpisem, pozycja listy, tabela, pasek postępu, okno, powiadomienie z „Cofnij”, stan pusty, szkielet ładowania.

Wszystkie stoją na stronie `/podglad` (tylko tryb deweloperski albo `UI_PREVIEW=1` w testach; na serwerze firmy: 404). Strona nie woła API i ma wyłącznie zmyślone dane, bo jej kod i tak jest w plikach aplikacji. Nowy komponent dopisz tam z długą nazwą i kwotą: ta strona jest też celem testów w przeglądarce i `make shots`. Krótka kolumna w tabeli (numer, data, kwota, jednostka, przyciski) ma `isShort`, żeby nie łamała się w środku. Tabela z wieloma kolumnami ma `isWide`: w średniej karcie zostaje listą.

- Rama daje stany wspólne dla wszystkich ekranów: brak internetu (pasek nad treścią), awaria ekranu z ponowieniem, zły adres albo brak prawa (ten sam komunikat, żeby nie zdradzać, że coś istnieje).
- Każdy ekran ma stany: pusty, ładowanie, błąd, brak sieci, brak prawa (wzór: `Stany`). Każdy mówi, co zrobić.
- Reakcja do 100 ms: zapis optymistyczny dla czynności odwracalnych. Pieniądze i wysyłka czekają na serwer.
- Długie nazwy: sprawdzaj na „Gospodarstwo Agroturystyczne i Karczma Watra Wiśniewska-Kowalczyk sp. k.” i na kwocie `1 287 300,50 zł`. Nic nie wychodzi poza kartę.
- Wykresy: własny SVG, dopóki wystarcza. Biblioteka dopiero z uzasadnieniem w PR.

## 6. Pilność (kolejność na ekranie Dziś)

Liczy ją domena (`apps/today/domain/urgency.py`), ekran tylko układa. Skala od 0 do 1. Wartości są w jednym pliku i mają przypadki testowe. To propozycja startowa do sprawdzenia z zespołem.

| Sytuacja | Pilność |
|---|---|
| termin minął (odpowiedź, Słowo, zadanie) | 1,0 |
| nowe zgłoszenie awarii bez pierwszej odpowiedzi | 0,9 |
| termin dziś, zostało mniej niż 2 godziny pracy | 0,9 |
| nowe zapytanie bez odpowiedzi | od 0,5 do 1,0, rośnie liniowo z czasem pracy do końca czasu obiecanego dla linii |
| termin dziś | 0,7 |
| szkic „klient czeka dziś” | 0,7 |
| termin do końca następnego dnia roboczego | 0,4, na końcu kolejki, przygaszone |
| sprawa załatwiona dziś | 0, schodzi z kolejki |

Przy równej pilności wcześniejszy termin jest wyżej. Rzecz, która czeka z dwóch powodów (odpowiedź i następny krok), bierze pilniejszy z nich.

Ekran pokazuje jedną najpilniejszą sprawę jako kartę główną z licznikiem czasu, kolejne cztery jako kafle i resztę jako listę. Czytnik ekranu dostaje zwykłą listę w tej samej kolejności. „Działa” piszemy tylko o sprzęcie, który nadzorujemy; w innym razie „bez zgłoszeń”.

Plansza `Main` pokazuje pilność jako góry, a `Teren` osobny ekran jednej sprawy. U nas pilność to karta główna z licznikiem i kolejność listy, bo góry nie mówią nic czytnikowi i nie mieszczą długich nazw. Na telefonie karta główna z jednym dużym przyciskiem jest na górze tego samego ekranu.

Kafle z kwotami (zysk, należności, cel) są na planszy `Main` pokazane jako możliwość. W fali 1A ekran Dziś nie pokazuje kwot. Kafel z kwotą wchodzi w 1B, jest domyślnie wyłączony i wymaga prawa.

## 7. Plansza → krok

Pliki: `prywatne/ekrany/premium/zrzuty/<nazwa>.jpg` i `zrodla/<nazwa>.dc.html`. Ekrany dalszych fal pokazują kierunek; szczegóły ustala rozpisanie fali.

| Plansza | Co pokazuje | Krok albo fala |
|---|---|---|
| `Main` | Dziś, PRO-KOM System | 1.9 |
| `Wyglad` | Wygląd: panel personalizacji | 0.6 |
| `Motyw-Noc` | Dziś, inny motyw | 0.6 (przykład motywu) |
| `Motyw-Koral` | Dziś, inny motyw | 0.6 (przykład motywu) |
| `Motyw-Grafit` | Dziś, inny motyw | 0.6 (przykład motywu) |
| `Noc-Klient` | Karta klienta, tryb ciemny | 0.6 (przykład motywu) |
| `Noc-Kalendarz` | Kalendarz, tryb ciemny | 0.6 (przykład motywu) |
| `Pasek-Start` | Pasek: zanim cokolwiek napiszesz | 0.6 |
| `Pasek-Zlec` | Pasek: zlecenie jednym zdaniem | 1.10 |
| `Pasek-Pytaj` | Pasek: pytanie i odpowiedź | 1.10; odpowiedzi z liczbami w fali 2 |
| `Pasek-Szukaj` | Pasek: jeden wyraz, wszystkie wyniki | 0.6; klienci, sprawy i szkice 1.10 |
| `Montaze` | Montaże: stanowisko instalatora | fala 3 |
| `Warsztat` | Warsztat: tablica Rabki i Zakopanego | fala 3 |
| `Naprawa` | Karta naprawy: test, klient, odbiór | fala 3 |
| `SerwisPoczta` | Wiadomości z napraw z podpowiedzią odpowiedzi | fala 3 |
| `SzablonyNapraw` | Szablony odpowiedzi serwisu | fala 3 |
| `SerwisPolaczenie` | Opis: co robimy w CRM, a co w panelu napraw | nie jest ekranem |
| `Sklep` | Dzień sklepu: stanowisko sprzedawcy | 5S.2 |
| `Wlasciciel` | Pulpit właściciela | fala 2 |
| `Ksiegowosc` | Zamknięcie miesiąca: stanowisko księgowości | fala 4 |
| `Moje` | Moje miejsce: prywatne notatki, pliki i linki | fala 2 |
| `PierwszyDzien` | Pierwszy dzień w systemie | 1B |
| `Stany` | Gdy czegoś brakuje | 0.6 |
| `Dziennik` | Dziennik zdarzeń | 1B |
| `NowyKlient` | Nowy klient | 1.3 (karta); zaproszenie w fali 3 |
| `Duplikaty` | Podwójne karty klientów | 1.3 |
| `OfertaEdytor` | Edytor oferty | 1.17 |
| `OfertaSzef` | Decyzja właściciela o ofercie | 1.17 |
| `OfertaObieg` | Etapy oferty i komunikaty; opis dla budującego | nie jest ekranem |
| `Promocje` | Promocje i kody rabatowe | fala 5 |
| `L-Zaproszenie` | Zaproszenie do Strefy | fala 3 |
| `L-Rejestracja` | Zakładanie konta w Strefie | fala 4 |
| `L-Logowanie` | Logowanie do Strefy | fala 3 |
| `L-Zespol` | Logowanie zespołu | 0.6 |
| `L-Haslo` | Nowe hasło | fala 3 |
| `L-Wygasl` | Link stracił ważność | fala 3 |
| `Klient` | Karta klienta | 1.3 |
| `Klienci` | Klienci: lista z sygnałami | 1.3 |
| `Oferty` | Oferty: pieniądze w toku i lista | 1.15 i 1.17 |
| `SzybkaOferta` | Szybka oferta przy ladzie | 1.18 |
| `Cennik` | Cennik usług | 1.12 |
| `Arkusz` | Oferta z arkusza | 1B |
| `Hurtownie` | Hurtownie i opiekunowie, szukanie w cennikach | 1B |
| `Proforma` | Proforma z kodem QR i potwierdzenie zamówienia | 1B |
| `Telefony` | Telefony i TV: cennik i reklamy w sklepach | fala 4 |
| `Allegro` | Allegro: zamówienia i zysk | fala 4 |
| `Przetargi` | Przetargi: terminy i dokumenty | fala 4 |
| `SklepSerwis` | Sklep i serwis: odbiory, pytania, naprawy | fala 5 |
| `Sprawy` | Sprawy: tablica etapów | 1.6 |
| `Sprawa` | Sprawa: historia, następny krok, dokumenty | 1.4–1.6 |
| `Zadania` | Zadania i projekty z akceptacją | 1.5; projekty w 1B |
| `Poczta` | Poczta: wszystkie skrzynki, mail staje się sprawą | fala 2 |
| `Polaczenia` | Połączenia: nieodebrane stają się zadaniem | fala 2 |
| `Kalendarz` | Kalendarz zespołu: wizyty, urlopy, auto | fala 2 |
| `Rozmowy` | Rozmowy: kanał firmowy i wątki przy sprawach | fala 3 |
| `Pulpit` | Układanie pulpitu | 1.19; układanie w 1B |
| `Zlecenia` | Zlecenia: lista kontrolna, czas, protokół | fala 3 |
| `Zakupy` | Zakupy: jedna lista do zamówienia | fala 3 |
| `Dokumenty` | Dokumenty: system zleca, Subiekt wystawia | fala 3 |
| `Kasy` | Kasy i odnowienia: terminy na liście i mapie | fala 3 |
| `Umowy` | Umowy i abonamenty: stały przychód | fala 3 |
| `OpiekaIT` | Opieka IT: zgłoszenia i opłacalność umów | fala 3 |
| `Gwarancje` | Gwarancje i reklamacje | fala 4 |
| `Naleznosci` | Należności i limit kupiecki | fala 2 |
| `KSeF` | Ceny zakupu prosto z KSeF | fala 2 |
| `Koszty` | Faktury kosztowe: opis, zatwierdzenie, księgowa | fala 4 |
| `CzasPracy` | Czas pracy: obecność, urlopy, ewidencja | obok fal |
| `Tablica` | Tablica firmy i Przydatne | fala 2 |
| `BazaWiedzy` | Baza wiedzy: instrukcje i rozwiązania awarii | od fali 2 |
| `Zasoby` | Zasoby firmy: kto odpowiada, najbliższy termin, koszty | od fali 2 |
| `Auto` | Karta auta: terminy, naprawy, koszty | od fali 2 |
| `Powierzone` | Sprzęt powierzony pracownikowi | od fali 2 |
| `FirmaTeraz` | Firma teraz: kto nad czym pracuje i czyj jest ruch | fala 2 |
| `Wyniki` | Sprzedaż i wyniki: zysk, skuteczność ofert, trzy miejsca strat | fala 2 |
| `Asystent` | Asystent AI: odpowiedź ze źródłami i jasne granice | od fali 2 |
| `Opinie` | Opinie: jedno pytanie po każdej sprawie | od fali 2 |
| `CentrumStrefy` | Centrum Strefy: co klienci robią w Strefach | fale 3 i 4 |
| `Ustawienia` | Ustawienia: osoby i role, progi, obietnice, połączenia | 1B |
| `Strefa` | Strefa Biznes, start | fale 3 i 4 |
| `Noc-Strefa` | Strefa Biznes, tryb ciemny | 0.6 (przykład motywu) |
| `SB-Opisz` | Strefa Biznes: opisz swoimi słowami | fale 3 i 4 |
| `SB-Sprzet` | Strefa Biznes: Twój sprzęt | fale 3 i 4 |
| `SB-Oferta` | Strefa Biznes: oferta, którą akceptujesz jednym przyciskiem | fale 3 i 4 |
| `SB-Dokumenty` | Strefa Biznes: dokumenty i faktury | fale 3 i 4 |
| `SB-Zamowienia` | Strefa Biznes: zamów ponownie | fale 3 i 4 |
| `SB-Firma` | Strefa Biznes: firma, osoby i zgody | fale 3 i 4 |
| `SB-Obietnica` | Strefa Biznes: obietnica i jak jej dotrzymujemy | fale 3 i 4 |
| `SB-Zgloszenie` | Zgłoszenie: Wi-Fi w pokojach | fale 3 i 4 |
| `SB-Nowe` | Konto przed potwierdzeniem | fala 4 |
| `SK-Start` | Strefa Klienta: start | fala 5 |
| `SK-Zakupy` | Strefa Klienta: zakupy i gwarancje | fala 5 |
| `SK-Naprawa` | Strefa Klienta: naprawa krok po kroku | fala 5 |
| `P-Oferta` | Oferta otwierana z linku, bez logowania | 1.16 podgląd; akceptacja w fali 2 |
| `SK-Kody` | Kody i promocje | fala 5 |
| `SK-Konto` | Moje konto | fala 5 |
| `T-Dzis` | Telefon zespołu, Dziś | 1.9 |
| `T-Noc` | Telefon zespołu, tryb ciemny | 0.6 (przykład motywu) |
| `T-Montaz` | Montaż w telefonie | fala 3 |
| `Teren` | System w telefonie Pawła | 1.9; protokół w fali 3 |
| `T-Warsztat` | Telefon serwisanta | fala 3 |
| `T-Sklep` | Telefon sprzedawcy | fala 5 |
| `T-Szef` | Telefon właściciela | fala 2 |
| `T-Zgoda` | Telefon właściciela: oferta do decyzji | 1.15 i 1.17 |
| `T-Oferty` | Telefon: oferty z etapem i prowadzącym | 1.17 |
| `T-BezSzefa` | Telefon Krystiana: szef nie zdążył, powód i wysłanie | 1.17 |
| `T-Sprzet` | Telefon: mój sprzęt i potwierdzenie odbioru | od fali 2 |
| `T-Naprawa` | Telefon: karta naprawy | fala 3 |
| `T-Odpowiedz` | Telefon: odpowiedź klientowi z szablonu | fala 3 |
| `T-Klienci` | Klienci w telefonie | 1.3 |
| `T-Klient` | Telefon: karta klienta | 1.3 |
| `T-Zapis` | Telefon: Szybki zapis | 1.8 |
| `T-Rozmowa` | Rozmowa zespołu w telefonie | fala 3 |
| `T-Powiadomienia` | Powiadomienia w telefonie | 1.5 i 1.9 |
| `T-Czas` | Telefon: czas pracy | obok fal |
| `T-Moje` | Moje miejsce w telefonie | fala 2 |
| `T-Wiecej` | Menu w telefonie | 0.6 |
| `T-Wyglad` | Telefon zespołu, wygląd | 0.6 |
| `T-Zaproszenie` | Zaproszenie w telefonie | fala 3 |
| `T-Logowanie` | Logowanie w telefonie | fala 3 |
| `Telefon` | Strefa w telefonie | fale 3 i 4 |
| `TB-Sprzet` | Strefa Biznes: sprzęt w telefonie | fale 3 i 4 |
| `TB-Opisz` | Strefa Biznes: napisz do opiekuna | fale 3 i 4 |
| `TB-Oferta` | Strefa Biznes: oferta w telefonie | fale 3 i 4 |
| `TB-Dokumenty` | Strefa Biznes: dokumenty w telefonie | fale 3 i 4 |
| `P-QR` | Zgłoszenie z kodu QR na sprzęcie | fala 3 |
| `SK-Telefon` | Strefa Klienta w telefonie | fala 5 |
| `TK-Naprawa` | Strefa Klienta: naprawa w telefonie | fala 5 |
| `TK-Kody` | Strefa Klienta: kody w telefonie | fala 5 |
| `TK-Konto` | Strefa Klienta: konto w telefonie | fala 5 |
| `ES-Start` | E-sklep: pulpit | 1E.1 i 1E.15 |
| `ES-Zamowienia` | E-sklep: zamówienia | 1E.1 |
| `ES-Zamowienie` | E-sklep: jedno zamówienie | 1E.1 |
| `ES-Handlowiec` | E-sklep: wiadomość do handlowca | 1E.2 |
| `ES-Wysylki` | E-sklep: wysyłki i poczta hurtowni | 1E.3 i 1E.8 |
| `ES-Robot` | E-sklep: pobieranie oferty hurtowni | 1E.4 |
| `ES-Ceny` | E-sklep: ceny i progi | 1E.5 |
| `ES-Produkty` | E-sklep: produkty | 1E.6 |
| `ES-Produkt` | E-sklep: karta produktu | 1E.6 |
| `ES-Platnosci` | E-sklep: płatności i faktury | 1E.9 |
| `ES-Zwroty` | E-sklep: zwroty i szkody | 1E.10 |
| `ES-Rozmowy` | E-sklep: rozmowy i zapytania | 1E.11 |
| `ES-Koszyk` | E-sklep: koszyk dla klienta | 1E.11 |
| `ES-Promocje` | E-sklep: promocje i zestawy | 1E.12 |
| `ES-Witryna` | E-sklep: wygląd sklepu | 1E.13 |
| `ES-Zyski` | E-sklep: zyski | 1E.14 |
| `ES-Ruch` | E-sklep: ruch w sklepie | 1E.14 |
| `ES-Klienci` | E-sklep: klienci i opinie | 1E.14 |
| `ES-Automaty` | E-sklep: automaty | 1E.15 |
| `ES-Ustawienia` | E-sklep: ustawienia | 1E.15 |
| `T-ES-Start` | E-sklep w telefonie: pulpit | 1E.15 |
| `T-ES-Zamowienia` | E-sklep w telefonie: zamówienia | 1E.1 |
| `T-ES-Zamowienie` | E-sklep w telefonie: jedno zamówienie | 1E.3 |
| `T-ES-Handlowiec` | E-sklep w telefonie: do handlowca | 1E.2 |
| `T-ES-Zwrot` | E-sklep w telefonie: zwrot | 1E.10 |
| `T-ES-Rozmowa` | E-sklep w telefonie: rozmowa | 1E.11 |
| `T-ES-Zyski` | E-sklep w telefonie: zyski | 1E.14 |
| `Noc-ES-Start` | E-sklep: pulpit, tryb ciemny | 1E.15 |
| `Noc-ES-Zyski` | E-sklep: zyski, tryb ciemny | 1E.14 |
| `SS-Zadania` | Sklep stacjonarny: zadania i notatki | 5S.1 |
| `SS-Lada` | Sklep stacjonarny: przy ladzie | 5S.3 |
| `SS-Towar` | Sklep stacjonarny: towar na stanie | 5S.4 |
| `SS-Braki` | Sklep stacjonarny: zatowarowanie | 5S.5 |
| `SS-Cenowki` | Sklep stacjonarny: ceny i cenówki | 5S.6 |
| `SS-Dostawa` | Sklep stacjonarny: przyjęcie dostawy | 5S.7 |
| `SS-Zmiana` | Sklep stacjonarny: kasa i koniec dnia | 5S.8 |
| `SS-Zalega` | Sklep stacjonarny: co zalega | 5S.9 |
| `SS-Wyniki` | Sklep stacjonarny: wyniki | 5S.9 |
| `SS-Liczenie` | Sklep stacjonarny: liczenie towaru | 5S.10 |
| `SS-Plan` | Sklep stacjonarny: plan sklepu | 5S.10 |
| `T-SS-Start` | Sklep stacjonarny w telefonie: dzień | 5S.2 |
| `T-SS-Lada` | Sklep stacjonarny w telefonie: przy ladzie | 5S.3 |
| `T-SS-Notatka` | Sklep stacjonarny w telefonie: notatka | 5S.1 |
| `T-SS-Braki` | Sklep stacjonarny w telefonie: braki | 5S.5 |
| `T-SS-Dostawa` | Sklep stacjonarny w telefonie: dostawa | 5S.7 |
| `T-SS-Cenowka` | Sklep stacjonarny w telefonie: cenówka | 5S.6 |
| `Noc-Sklep` | Dzień sklepu, tryb ciemny | 5S.2 |
| `Noc-SS-Lada` | Przy ladzie, tryb ciemny | 5S.3 |

## 8. Teksty

- Po polsku, prostym językiem, bez żargonu. Zdania czynne.
- Przycisk mówi, co się stanie: „Wyślij ofertę”, „Zamknij sprawę”, nie „Zatwierdź”.
- Ta sama czynność ma tę samą nazwę wszędzie: przycisk „Wyślij ofertę” daje komunikat „Oferta wysłana”.
- Błąd mówi, co się stało i co zrobić. Nie przeprasza i nie jest ogólnikiem.
- Pusty ekran zaprasza do działania: „Nie ma jeszcze spraw. Zapisz pierwszą.”
- Daty i kwoty po polsku: „pt 10.10.2026”, „1 849,00 zł”.
- Nie łącz informacji kropką w środku wiersza („A · B · C”): użyj przecinka albo osobnego wiersza.

## 9. Kiedy ekran jest gotowy

- Najczęstsza czynność w najwyżej 3 dotknięciach.
- Reakcja widoczna do 100 ms.
- Działa klawiaturą, na telefonie i przy powiększeniu 200%.
- Oba tryby, jasny i ciemny, mają kontrast AA.
- Stany pusty, ładowanie, brak sieci, brak prawa i błąd mają własny tekst.
- Zrzuty 1440 i 390 px porównane z planszą, różnice opisane w PR.
- Paweł albo Kuba wykonuje zadanie bez tłumaczenia. Jeśli pyta „gdzie to jest?”, ekran wraca do poprawy. Ten test robi Krystian przy odbiorze.
