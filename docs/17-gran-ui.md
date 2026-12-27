# 17. Wygląd: Grań

System wygląda jak PRO-KOM. Zielona kreska spod logo staje się na ekranie żywa: prosta oznacza spokój, szczyt oznacza sprawę. Im wyższy szczyt, tym pilniej. Załatwiona sprawa opada.

Wzór wyglądu to komplet 61 plansz w `prywatne/ekrany/komplet/` (zrzuty) i `prywatne/ekrany/zrodla-ekranow/gran/` (źródła HTML). Zrzuty `prywatne/ekrany/01`–`09` pokazują stany planszy wzorcowej: Dziś, klient, oferta, koniec dnia, zgłoszenie w Strefie. Ekrany fal 2–5 pokazują kierunek: przed budową każdej fali szczegóły ustala rozpisanie fali i test z zespołem.

## 1. Tokeny

Jeden plik (`frontend/src/shared/ui/tokens.css`). Komponent nie zawiera koloru ani kroju wpisanego ręcznie.

| Token | Wartość | Użycie |
|---|---|---|
| `--ink` | `#161A17` | grafit: tekst, ciemne tło panelu |
| `--paper` | `#F4F5F1` | tło jasne |
| `--green` | `#45A02C` | kreska, akcent, stan „załatwione” |
| `--green-deep` | `#2E6E1C` | przycisk główny na jasnym tle |
| `--biz-navy` | `#0A1430` | Strefa Biznes: tło ciemne |
| `--biz-paper` | `#E9EDF6` | Strefa Biznes: tło jasne |
| `--biz-blue` | `#244FB0` | Strefa Biznes: kreska i akcent |
| `--biz-blue-on-dark` | `#4A7BE0` | Strefa Biznes: przycisk na ciemnym tle |

- Kroje: Archivo 800 w szerokości 108–118% na nagłówki, Manrope na resztę. Pliki krojów w repozytorium, bez pobierania z zewnątrz.
- Tekst od 15 px. Cel dotyku od 44 px. Kontrast co najmniej AA.
- Logo zostaje nietknięte: księga znaku zabrania przeróbek. Grań to osobny element pod nim.
- Kolory stanów (pilne, ostrzeżenie, błąd) zawsze idą w parze z ikoną i słowem.
- Tryb ciemny i jasny wynikają z tokenów, nie z osobnych stylów komponentów.

## 2. Komponenty

- Baza: shadcn/ui, kopiowane do `src/shared/ui` i dostosowane do tokenów. Sprawdź w kroku 0.6, na której bibliotece podstaw stoi aktualna wersja, i zapisz wybór w PR.
- Przejścia między ekranami: wbudowane przejścia widoków Reacta. Dodatkowa biblioteka animacji tylko wtedy, gdy pojawi się przestawianie list.
- Reakcja na działanie widoczna do 100 ms: zapis optymistyczny dla czynności odwracalnych, cofany przy błędzie. Pieniądze i wysyłka czekają na serwer.
- Każdy ekran ma stany: pusty, ładowanie, błąd, brak sieci, brak prawa. Każdy z własnym, ludzkim tekstem.

## 3. Grań

Jeden komponent `src/shared/gran`: własny SVG z testami. Żadna biblioteka wykresów.

### Reguły

1. Wysokość zawsze z danych. Nigdy ozdoba.
2. Wysokość nigdy sama: przy szczycie są słowa (kto, czego potrzebuje) i godzina.
3. Najwyżej 7 szczytów. Reszta jest w liście pod spodem. Lista jest zawsze dostępna jako równorzędny widok.
4. Czytnik ekranu dostaje zwykłą listę spraw w tej samej kolejności.
5. Ruch do 0,8 s i tylko po działaniu człowieka. Przy `prefers-reduced-motion` bez animacji.
6. „Działa” piszemy tylko o sprzęcie, który nadzorujemy. W innym razie „bez zgłoszeń”. „Przekazane” to nie „załatwione”.

### Pilność (wysokość szczytu)

Liczy ją domena (`apps/today/domain/urgency.py`), ekran tylko rysuje. Skala od 0 do 1. Wartości są w jednym pliku i mają przypadki testowe. To propozycja startowa do sprawdzenia z zespołem.

| Sytuacja | Pilność |
|---|---|
| termin minął (odpowiedź, Słowo, zadanie) | 1,0 |
| nowe zgłoszenie awarii bez pierwszej odpowiedzi | 0,9 |
| termin dziś, zostało mniej niż 2 godziny pracy | 0,9 |
| nowe zapytanie bez odpowiedzi | od 0,5 do 1,0, rośnie liniowo do końca czasu obiecanego dla linii |
| termin dziś | 0,7 |
| szkic „klient czeka dziś” | 0,7 |
| termin jutro | 0,4, rysowane blado w tle |
| sprawa załatwiona dziś | 0, kreska opada |

Przy równej pilności wcześniejszy termin jest z lewej.

### Gdzie występuje

| Ekran | Co pokazuje kreska |
|---|---|
| Dziś | sprawy i obietnice na dziś, blado jutro; gdy wszystko załatwione, ziemia jest zielona, a kreska biała |
| Karta klienta | ostatnie 12 miesięcy: szczyty to chwile, gdy byliśmy potrzebni |
| Strefa Biznes | sprzęt klienta w granacie; zgłoszenie tworzy szczyt, naprawa go wygładza |
| Telefon serwisanta | jedna sprawa i jeden duży przycisk, który zmienia się z etapem |

## 4. Mapa ekranów

### Menu systemu

Sześć obszarów, te same co w `19-katalog-funkcji.md`. Pozycja menu pojawia się dopiero wtedy, gdy jej moduł jest włączony (`05-rdzen.md`).

| Obszar | Pozycje |
|---|---|
| Dziś | Pulpit, Sprawy, Zadania, Poczta, Połączenia, Kalendarz, Rozmowy |
| Sprzedaż | Klienci, Oferty, Szybka oferta, Cennik usług, Hurtownie, Telefony i TV, Allegro, Przetargi, Sklep i serwis |
| Realizacja | Zlecenia, Zakupy, Dokumenty, Kasy i odnowienia, Umowy, Opieka IT, Gwarancje |
| Pieniądze | Należności, Ceny z KSeF, Faktury kosztowe |
| Zespół | Czas pracy, Projekty, Tablica firmy, Baza wiedzy, Zasoby |
| Firma | Firma teraz, Sprzedaż i wyniki, Asystent AI, Opinie, Centrum Strefy, Ustawienia |

Pole Szybkiego zapisu jest w nagłówku każdego ekranu. Telefon ma pięć zakładek: Dziś, Klienci, plus (Szybki zapis), Rozmowy, Więcej. Strefa Biznes ma własne menu: Start, Opisz, Sprzęt, Oferty, Dokumenty, Zamówienia, Firma, Obietnica.

### Plansza → funkcja → krok

Nazwa planszy to nazwa pliku w `prywatne/ekrany/komplet/` (`.png`) i `prywatne/ekrany/zrodla-ekranow/gran/` (`.dc.html`).

| Plansza | Funkcja | Krok albo fala |
|---|---|---|
| `Main` | Dziś z Granią, karta klienta, edytor oferty (trzy widoki jednej planszy) | 1.9, 1.3, 1.17 |
| `Sprawy` | Sprawy: tablica etapów | 1.6 |
| `Sprawa` | Sprawa: historia, następny krok, zadania, dokumenty | 1.4–1.6 |
| `Zadania` | Zadania; Projekty z akceptacją | 1.5; fala 1B |
| `Poczta` | Poczta | fala 2 |
| `Polaczenia` | Połączenia | fala 2 |
| `Kalendarz` | Kalendarz | fala 2 |
| `Rozmowy` | Rozmowy | fala 3 |
| `Pulpit` | Pulpit ról; układanie pulpitu | 1.19; fala 1B |
| `Klienci` | Klienci: lista | 1.3 |
| `Oferty` | Oferty: lista, zgody, powody przegranych | 1.15, 1.17 |
| `SzybkaOferta` | Szybka oferta | 1.18 |
| `Cennik` | Cennik usług | 1.12 |
| `Arkusz` | Oferta z arkusza | fala 1B |
| `Hurtownie` | Hurtownie i opiekunowie, szukanie w cennikach | fala 1B |
| `Proforma` | Proforma z kodem QR, potwierdzenie zamówienia | fala 1B |
| `Telefony` | Telefony i TV | fala 4 |
| `Allegro` | Allegro | fala 4 |
| `Przetargi` | Przetargi | fala 4 |
| `SklepSerwis` | Sklep i serwis | fala 5 |
| `Zlecenia` | Zlecenia | fala 3 |
| `Zakupy` | Zakupy | fala 3 |
| `Dokumenty` | Faktury zlecane Subiektowi | fala 3 |
| `Kasy` | Kasy i odnowienia | fala 3 |
| `Umowy` | Umowy i abonamenty | fala 3 |
| `OpiekaIT` | Opieka IT | fala 3 |
| `Gwarancje` | Gwarancje i reklamacje | fala 4 |
| `Naleznosci` | Należności i limit kupiecki | fala 2 |
| `KSeF` | Ceny zakupu z KSeF | fala 2 |
| `Koszty` | Faktury kosztowe | fala 4 |
| `CzasPracy` | Czas pracy | obok fal |
| `Tablica` | Tablica firmy, Przydatne | fala 2 |
| `BazaWiedzy` | Baza wiedzy | od fali 2 |
| `Zasoby` | Zasoby firmy | od fali 2 |
| `FirmaTeraz` | Firma teraz | fala 2 |
| `Wyniki` | Sprzedaż i wyniki | fala 2 |
| `Asystent` | Asystent AI | od fali 2 |
| `Opinie` | Opinie | od fali 2 |
| `CentrumStrefy` | Centrum Strefy | fale 3 i 4 |
| `Ustawienia` | Ustawienia | fala 1B |
| `Teren` | Telefon: jedna sprawa w terenie | 1.9 (etap sprawy); protokół w fali 3 |
| `T-Dzis` | Telefon: Dziś | 1.9 |
| `T-Zapis` | Telefon: Szybki zapis | 1.8 |
| `T-Klient` | Telefon: karta klienta | 1.3 |
| `T-Czas` | Telefon: czas pracy | obok fal |
| `T-Zgoda` | Telefon: zgoda na rabat | 1.15 |
| `P-QR` | Zgłoszenie z kodu QR, bez logowania | fala 3 |
| `P-Oferta` | Oferta z linku, bez logowania | 1.16 (podgląd); akceptacja w fali 2 |
| `Strefa` | Strefa Biznes: start i zgłoszenie | fale 3 i 4 |
| `Telefon` | Strefa Biznes w telefonie | fale 3 i 4 |
| `SB-Opisz` | Strefa Biznes: opisz swoimi słowami | fale 3 i 4 |
| `SB-Sprzet` | Strefa Biznes: sprzęt i terminy | fale 3 i 4 |
| `SB-Oferta` | Strefa Biznes: oferta | fale 3 i 4 |
| `SB-Dokumenty` | Strefa Biznes: dokumenty | fale 3 i 4 |
| `SB-Zamowienia` | Strefa Biznes: zamówienia | fale 3 i 4 |
| `SB-Firma` | Strefa Biznes: firma, osoby, zgody | fale 3 i 4 |
| `SB-Obietnica` | Strefa Biznes: obietnica | fale 3 i 4 |
| `SK-Start` | Strefa Klienta: start | fala 5 |
| `SK-Zakupy` | Strefa Klienta: zakupy i gwarancje | fala 5 |
| `SK-Naprawa` | Strefa Klienta: naprawa | fala 5 |
| `SK-Telefon` | Strefa Klienta w telefonie | fala 5 |

Zrzuty stanów planszy wzorcowej: `01-dzis.png`, `05-klient.png`, `06-oferta.png`, `07-dzis-koniec-dnia.png` (plansza `Main`), `02-telefon-serwisanta.png`, `09-telefon-na-miejscu.png` (`Teren`), `03-strefa-biznes.png`, `08-strefa-zgloszenie.png` (`Strefa`), `04-strefa-telefon.png` (`Telefon`).

Ekrany bez planszy (logowanie, wyszukiwarka, katalog, stany pusty i błędu) projektujesz z tych samych tokenów i komponentów. Zrzuty z PR są wtedy wzorem dla kolejnych ekranów.

### Klocki widoczne na planszach

Generator plansz (`prywatne/ekrany/zrodla-ekranow/generator/lib.py`) nazywa klocki, z których złożone są ekrany. To dobra lista startowa komponentów w `src/shared/ui`:

| Klocek | Zastosowanie |
|---|---|
| przycisk: główny, drugi, na ciemnym tle, Strefy Biznes | jedna czynność główna na ekran |
| znacznik stanu | zawsze ikona i słowo: w porządku, uwaga (zegar), pilne (trójkąt), neutralny |
| karta jasna i karta ciemna | ciemna karta tylko dla jednej najważniejszej rzeczy na ekranie |
| liczba z podpisem | wielkość pisana krojem nagłówków, pod nią jedno zdanie |
| tabela danych | zwykła tabela, jeden wiersz nagłówka, przewijanie w pudełku na wąskim ekranie |
| pozycja listy | tytuł, jedno zdanie, stan albo przycisk po prawej |
| pasek postępu, mała Grań | zawsze z liczbą obok; wysokość i długość z danych |
| powłoki | system (6 obszarów), telefon (5 zakładek), Strefa Biznes (granat), Strefa Klienta |

## 5. Teksty

- Po polsku, prostym językiem, bez żargonu. Zdania czynne.
- Przycisk mówi, co się stanie: „Wyślij ofertę”, „Zamknij sprawę”, nie „Zatwierdź”.
- Ta sama czynność ma tę samą nazwę wszędzie: przycisk „Wyślij ofertę” daje komunikat „Oferta wysłana”.
- Błąd mówi, co się stało i co zrobić. Nie przeprasza i nie jest ogólnikiem.
- Pusty ekran zaprasza do działania: „Nie ma jeszcze spraw. Zapisz pierwszą.”
- Daty i kwoty po polsku: „pt 10.10.2026”, „1 849,00 zł”.

## 6. Kiedy ekran jest gotowy

- Najczęstsza czynność w najwyżej 3 dotknięciach.
- Reakcja widoczna do 100 ms.
- Działa klawiaturą, na telefonie i przy powiększeniu 200%.
- Stany pusty, ładowanie, brak sieci i błąd mają własny tekst.
- Zrzuty 1440 i 390 px porównane ze wzorem, różnice opisane w PR.
- Paweł albo Kuba wykonuje zadanie bez tłumaczenia. Jeśli pyta „gdzie to jest?”, ekran wraca do poprawy. Ten test robi Krystian przy odbiorze.
