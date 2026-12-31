# 22. Pasek u góry

Jedno pole na każdym ekranie panelu: szuka, przechodzi, odpowiada na proste pytania i zleca czynności. Wzór: `Pasek-Start`, `Pasek-Zlec`, `Pasek-Pytaj`, `Pasek-Szukaj`. Decyzja: ADR 0015.

## 1. Zachowanie

- Ctrl K albo dotknięcie ustawia kursor. Strzałki wybierają, Enter wykonuje, Escape zamyka i wraca do miejsca, w którym była osoba.
- Okno wyników zaczyna się równo z polem, a kończy równo z ostatnim skrótem w górnym menu (decyzja Krystiana z 29.12.2026, szerzej niż na planszach). Bez skrótów pole i okno sięgają do przycisków po prawej, najwyżej 1040 px. Na telefonie pasek otwiera lupa, a okno ma szerokość ekranu.
- Skróty w górnym menu to na razie cztery pierwsze ekrany osoby.
- Od kroku 0.6 pasek zna tylko ekrany osoby i akcję „Wyślij uwagę”, a od 1.8 także „Nowa sprawa: …”, która otwiera Szybki zapis z wpisanym tekstem. Od 1.10 zna też klientów, sprawy i szkice, a z nimi pojawiają się filtry.
- Pusty pasek pokazuje jedną rzecz do zrobienia teraz (pierwszą z ekranu „Dziś”), ostatnio otwarte i najwyżej cztery przykłady zdań: tylko te, które osoba może wykonać. Przykład wpisuje się w pole i niczego nie robi. Kto nie ma prawa do szukania, widzi listę swoich ekranów.
- „Ostatnio otwarte” to trzej ostatni klienci albo sprawy otwarte z paska. Zostają tylko w pamięci strony i znikają po jej odświeżeniu, żeby nazwy klientów nie leżały w przeglądarce.
- Filtry: Wszystko, Akcje, Klienci, Sprawy, Szkice, Ekrany, widoczne po wpisaniu tekstu. Dokumenty dojdą z ofertami.
- Czynność z grupy „Zrób” zapisuje się dopiero po Enterze na propozycji, którą widać. Enter naciśnięty za wcześnie, w pierwszej chwili po jej pojawieniu się albo przytrzymany niczego nie zapisuje. Tak samo dotknięcie propozycji, która dopiero wskoczyła na listę. Propozycja z poprzedniego tekstu znika od razu przy pisaniu.
- Gdy brakuje terminu albo treści, termin minął lub coś jest niepewne, Enter otwiera okno „Nowe zadanie” z tym, co już wiadomo. To samo okno wraca po nieudanym zapisie i mówi, dlaczego. Ponowienie bez zmian nie doda zadania drugi raz. Zamknięcie okna bez zapisu oddaje zdanie do pola. Gdy w zdaniu nie wiadomo, o którą osobę z zespołu chodzi, okno każe ją wybrać. Telefon bez numeru albo niepewny otwiera kartę klienta. „Zadzwoń do … jutro o 9” to przypomnienie „Zadzwonić: …”, a nie telefon teraz.
- Zadanie bez treści dostaje tytuł „Skontaktować się: …”.
- Kwota: Enter kopiuje tę, której ktoś jeszcze nie znał.
- Kolejność grup: odpowiedź, czynność, klienci, sprawy, szkice, dokumenty, ekrany, „Nowa sprawa”. Wyjątek: ekran, którego nazwa zaczyna się od wpisanego tekstu, jest pierwszy, żeby wyniki z serwera nie podmieniły Entera.
- Enter naciśnięty, zanim przyjdą wyniki, czeka na nie najwyżej 3 sekundy i otwiera pierwszy. Każdy następny ruch go unieważnia. Bez sieci działa od razu na tym, co jest: ekrany i „Nowa sprawa”.
- Tekstu dłuższego niż 200 znaków pasek nie szuka: to wklejony mail, czyli „Nowa sprawa”.
- Szkic otwiera się na ekranie „Do uzupełnienia” (`?szkic=`), także cudzy, jeśli osoba ma do niego prawo. Szkic dokończony i szkic bez prawa mówią to samo.
- „Nowa sprawa: …” jest zawsze na końcu, a gdy nic innego nie pasuje, jest jedyna. To wejście do Szybkiego zapisu (`06-klienci-sprawy.md` §4): tekst nigdy nie przepada.
- Dyktowanie: klawiatura telefonu. Własny mikrofon dopiero po osobnej decyzji.

## 2. Podział pracy

| Warstwa | Co robi |
|---|---|
| ekran (`src/features/command-bar/`) | wpisywanie, wybór, natychmiastowe wyniki z listy ekranów i akcji, które osoba ma w menu |
| serwer, `POST /api/v1/search` | klienci, sprawy, szkice, później dokumenty; tylko z prawem do rekordu; literówki i brak polskich znaków. Tekst idzie w treści żądania, a nie w adresie, żeby telefon klienta nie został w logach |
| serwer, `POST /api/v1/command/parse` | tekst na propozycję czynności: rodzaj, klient, osoba, termin, treść |
| zwykłe czynności klocków | wykonanie; pasek nie ma własnej ścieżki zapisu |

Rozpoznawanie jest na serwerze w czystym Pythonie (`core/command/domain/`), bo zna klientów, dni robocze i uprawnienia. Rozpoznanie to **propozycja**: ekran pokazuje, co powstanie, zanim ktoś naciśnie Enter. Klocek rejestruje swoje polecenia tak samo jak prawa i pozycje menu; rdzeń nie zna klocków z nazwy.

Odpowiedź to lista propozycji, najlepsza pierwsza. Jest ich więcej, gdy imię albo nazwa pasuje do dwóch lub trzech klientów; przy czterech pasek nie wybiera nikogo. Każda mówi, czego jeszcze brakuje (`needs`) i na co spojrzeć (`warning`: święto, weekend, już minął, poza godzinami pracy albo „niepewne”).

## 3. Co rozumie

| Zdanie | Wynik | Krok |
|---|---|---|
| nazwa ekranu albo akcji | przejście | 0.6 |
| klient, numer sprawy albo oferty | wyniki z grupami | 1.10 |
| „przypomnij Maria jutro o 9” | przypomnienie przy kliencie, termin w strefie Europe/Warsaw | 1.10 |
| „zadanie dla Pawła wymienić rolki w środę” | zadanie z osobą i terminem | 1.10 |
| „umów wizytę …” | zapis w kalendarzu | z klockiem kalendarza |
| „zadzwoń do …” | numer do kliknięcia i ślad na osi czasu | 1.10 |
| 10 cyfr z poprawną sumą kontrolną NIP | istniejąca karta albo „Nowa sprawa”, a przy dokończeniu numer trafia do nowej karty; nowa firma z GUS, gdy będzie GUS | 1.10 |
| 9 cyfr | karta z tym numerem albo nowy szkic | 1.10 |
| „1200 netto”, „1200 brutto” | druga kwota i VAT; liczy serwer, `Decimal` | 1.10 |
| „oferta dla …” | nowa oferta z klientem | 1.17 |
| „kto zalega”, „zysk” | liczba i przejście do listy; tylko z prawem | fala 2 |
| „notatka …”, „wolne 8 stycznia”, „przerwa” | klocki Moje miejsce i Czas pracy | z klockiem |

Zwykłe działania („3200 + 23%”) dodajemy tylko wtedy, gdy zespół o nie poprosi.

### Jak czyta zdanie

- Polecenie poznaje po początku zdania. Bez prawa albo z wyłączonym klockiem to zdanie jest zwykłym tekstem do zapisania, dokładnie tak samo jak zdanie o kliencie, którego nie ma.
- Dni: „dziś”, „jutro”, „pojutrze”, „za 3 dni”, „za tydzień”, „w środę” (zawsze następna), „4 stycznia”, „4.01”. Bez roku: najbliższa taka data. Sama godzina: najbliższa taka godzina.
- Cena, długość, adres urządzenia i liczba sztuk to nie termin: „faktura 10.12 netto”, „kabel 3.12 m”, „o 2 kamery”.
- Bez godziny przypomnienie jest na początek pracy, a zadanie na jej koniec.
- Klient: najwięcej wspólnych słów z nazwą, skrótem albo osobą kontaktową, w dowolnej odmianie. Samo „hotel” albo „pensjonat” nikogo nie wskazuje.
- Wymieniona osoba: „zadzwoń do Zenona” podaje numer Zenona, a nie głównej osoby w firmie. Gdy Zenon nie ma numeru, propozycja mówi, że go brakuje.
- „Niepewne” jest wtedy, gdy słowo obok nazwy się nie zgadza („Marka Nowaka”, a znamy tylko Marka Zmyślonego), w jednej firmie są dwie takie osoby albo dzień tygodnia nie pasuje do daty. Takiej propozycji ekran nie wykonuje od razu po Enterze.
- „dla Pawła” to osoba z zespołu, a gdy takiej nie ma, zostaje w treści.
- „Cofnij” po zadaniu usuwa je, przez 10 minut, dopóki nikt go nie zmienił ani nie zakończył, i tylko u osoby, która je dodała. Gdy zadanie powstało ze szkicu, szkic wraca na listę „Do uzupełnienia”. Dziennik zachowuje dodanie i cofnięcie.
- „Zadzwoń” zapisuje na osi czasu klienta, że ktoś zaczął dzwonić, a nie że klient odebrał.

## 4. Zasady

- Bez AI. Te same słowa dają zawsze ten sam wynik. AI może później zaproponować rozpoznanie, gdy reguły nie znalazły nic, i też tylko jako propozycję.
- Czynność z pieniędzmi, wysyłką albo usunięciem otwiera swój ekran. Pasek nigdy nie wykonuje jej od razu.
- Czynność odwracalna daje komunikat z „Cofnij”.
- Brak prawa wygląda jak brak wyniku: pasek nie zdradza, że coś istnieje.
- Treść wpisana w pasek nie trafia do logów. Dziennik zdarzeń dostaje samą czynność.
- Odmiana nazw: dopasowanie po rdzeniu słowa i `pg_trgm`. Przypadki w `shared/test-vectors/commands.jsonl`: „Hotelu Halny”, „Karczmy Watra”, „w Jodle”, „Zajeździe Luboń”, „w środę” powiedziane w środę (następna środa).

## 5. Szybkość

Pierwsze wyniki z listy ekranów w tej samej klatce, z serwera do 200 ms na danych ćwiczebnych. Zapytanie 120 ms po ostatnim znaku; odpowiedź na starszy tekst jest pomijana.
