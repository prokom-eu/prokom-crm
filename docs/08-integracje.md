# 08. Integracje

Każdy zewnętrzny system ma port, adapter i atrapę. Żaden test nie łączy się z prawdziwą usługą. Zanim zbudujemy moduł na integracji, robimy próbę z wynikiem „tak” albo „nie” (skill `/spike`).

## 1. Mapa

| Z czym | Co płynie | Kierunek | Fala | Próba |
|---|---|---|---|---|
| Subiekt GT | kontrahenci, sprzedaż, towary, zakupy | odczyt przez program w firmie | 1A | krok 0.8 |
| GUS (BIR1) | dane firmy po NIP | odczyt | 1A | nie trzeba (usługa udokumentowana) |
| prokombiznes.pl | katalog produktów ze zdjęciami | jednorazowy import | 1A | nie trzeba |
| Pliki hurtowni | ceny i dostępność z Excela i CSV | import pliku | 1B | krok 0.13 |
| SeKaFi | kasy i terminy przeglądów | odczyt przez program w firmie | 1 odczyt, 3 praca | krok 0.10 |
| KSeF | faktury zakupu z pozycjami | odczyt | 2 | krok 0.12 |
| Skrzynki pocztowe | odbiór i wysyłka (IMAP, SMTP) | oba | 2 | krok 0.11 |
| Formularze stron | zapytania z czterech stron | odbiór | 2 | nie trzeba (kontrakt jest w repozytorium stron) |
| Subiekt GT przez Sferę | ZK, faktura zaliczkowa, WZ, faktura końcowa | zapis na zlecenie CRM | 3 | krok 0.9 |
| prokomserwis.pl (panel napraw) | naprawy, etapy, wiadomości, liczby do pulpitu | odczyt w fali 2, czynności w fali 3 | 2 i 3 | przed falą 2 |
| Allegro, CEIDG, e-Zamówienia | zamówienia, nowe firmy, ogłoszenia | odczyt | 4 | przed falą 4 |

## 2. Program w firmie (`agent/` i klocek `bridge`)

Na komputerze w firmie działa mała usługa, która tylko odczytuje dane i wysyła je do CRM. Bazy Subiekta nie wystawiamy do internetu, a CRM nie może jej uszkodzić.

```
komputer w firmie                         serwer CRM
┌──────────────────────────┐   HTTPS    ┌──────────────────────────┐
│ agent (usługa Windows)   │ ─────────▶ │ /api/bridge/v1/batches   │
│  czyta: Subiekt, SeKaFi  │  token     │  poczekalnia → klocki    │
│  konto tylko do odczytu  │            │                          │
└──────────────────────────┘            └──────────────────────────┘
```

Zasady:

- Połączenie zawsze wychodzi z firmy. Na komputerze w firmie nie otwieramy żadnego portu.
- Program łączy się z bazami kontem tylko do odczytu. Nie zapisuje do Subiekta ani SeKaFi. Zapis do Subiekta w fali 3 idzie wyłącznie przez Sferę, osobnym, jawnie włączanym modułem.
- Dane idą paczkami. Paczka ma rodzaj, wersję formatu i identyfikator. Powtórzona paczka jest pomijana.
- Program pamięta, dokąd wysłał. Po przerwie nadrabia. Gdy komputer jest wyłączony, CRM pokazuje, od kiedy nie ma danych.
- Token usługi jest w ustawieniach programu na komputerze w firmie, nie w repozytorium. Wymiana tokenu to czynność właściciela systemu.
- Program loguje liczby i błędy, nigdy treść rekordów.
- CRM niczego nie nadpisuje po cichu: rekord z paczki trafia do poczekalni, a klocek docelowy decyduje, co z nim zrobić.

| Dane | Do czego | Odświeżanie |
|---|---|---|
| kontrahenci | karty klientów, scalane po NIP | codziennie |
| faktury sprzedaży i pozycje | „co klient kupił” na karcie | codziennie |
| towary | wyszukiwanie przy ofercie | codziennie |
| faktury zakupu | ostatnia cena zakupu, data i hurtownia | codziennie |
| sprzedaż dnia | obrót w raporcie (fala 2) | wieczorem |
| urządzenia i przeglądy z SeKaFi | sprzęt klienta i terminy (fala 3) | codziennie albo z pliku |

Jak działa program (`agent/`):

- Źródło to port z jedną czynnością: „podaj rekordy po tym miejscu, najstarsze pierwsze”. Program nie wie, czym jest to miejsce, tylko je pamięta.
- Paczka i nowe miejsce w źródle zapisują się razem, w pliku na komputerze w firmie. Po zaniku prądu nic nie ginie i nic się nie powtarza pod innym numerem. Wysłana paczka znika z tego pliku.
- Źródło jest czytane raz na dobę, od ostatniego miejsca. Pusta paczka też idzie: mówi, że źródło odczytano i nie ma nic nowego.
- Za dostarczoną program uznaje tylko paczkę, której numer CRM powtórzył w odpowiedzi. Samo „200” mogłoby pochodzić od pośrednika w sieci.
- Zaległe paczki idą od najstarszej, a dopóki nie dojdą, źródło nie jest czytane dalej. Dane klientów nie zbierają się więc na komputerze w firmie. Brak sieci, awaria CRM i odrzucony token zatrzymują wysyłkę; przerwy rosną od 1 do 30 minut.
- Na jednym folderze działa jedna kopia programu. Dwie wysłałyby te same rekordy pod różnymi numerami.
- Paczka ma najwyżej 200 rekordów i 900 kB. Mówi też, kiedy odczytano źródło: po przerwie albo po `--put-back` starsza kopia rekordu może przyjść po nowszej, więc klocek porównuje czas odczytu, a nie kolejność przyjścia.
- Rekord, którego nie da się wysłać (uszkodzony tekst, za duży, bez numeru albo z numerem dłuższym niż 100 znaków), jest pomijany z wpisem w dzienniku: rodzaj, numer w źródle i powód.
- Paczka, której CRM nie umie odczytać, jest odkładana, a następne idą dalej. Odmowa liczy się tylko z kodem błędu CRM: źle ustawiony serwer odpowiada tak samo na wszystko i odłożyłby całą kolejkę. Paczka, która nie może przejść ponad dobę, jest błędem w dzienniku (`batch_stuck`). Po aktualizacji wraca opcją `--put-back`. Po 30 dniach jest usuwana, a jej źródło czytane od początku, żeby rekordy nie przepadły.
- Adres CRM musi zaczynać się od `https://`, certyfikat musi być poprawny, a przekierowania są odrzucane. Program nie czyta ustawień połączenia ze zmiennych komputera, bo mogłyby zmienić miejsce, do którego idzie token.
- Plik ustawień i plik z zaległymi paczkami mają być czytelne tylko dla konta usługi, a dysk tego komputera zaszyfrowany (BitLocker): skasowane dane mogą zostać w wolnych sektorach. Do czasu instalatora ustawia to osoba, która uruchamia program (`docs/16`, S54).
- Zmyślonych klientów program wysyła tylko z opcją `--practice` i pamięta ich w osobnym pliku.

Co robi CRM z paczką (klocek `bridge`):

- Zna rodzaje danych i ich wersje. Nieznany rodzaj albo wersja to odmowa z kodem `unknown_batch_format`, a następne paczki wchodzą normalnie.
- Paczka ma najwyżej 500 rekordów, a każdy rekord ma niepusty, niepowtórzony identyfikator ze źródła, do 100 znaków, i płaską treść: tekst, liczby całkowite, tak/nie albo brak. Inaczej: `invalid_batch`. Odmowa to sam kod, bez listy błędów: program czyta tylko krótką odpowiedź.
- Zgubiona odpowiedź: program wysyła tę samą paczkę jeszcze raz, a CRM rozpoznaje ją po numerze i skrócie treści. Przyjęta zostaje przyjęta, także gdy w międzyczasie zmienił się program albo serwer. Ten sam numer z inną treścią to `batch_number_reused`.
- Paczka wchodzi cała albo wcale. Dziennik zdarzeń dostaje rodzaj i liczbę rekordów, nigdy treść.
- `POST /api/bridge/v1/batches` przyjmuje paczkę i odpowiada `201` z jej numerem. Złej paczce odpowiada kodem błędu, a zły i wycofany token dostają to samo `401`. Odmowa tokenu zostawia zdarzenie, najwyżej jedno na 10 minut.
- W bazie jest tylko skrót tokenu. Sam token widać raz, przy wydaniu. Komputery i tokeny prowadzi tylko właściciel systemu (`/api/v1/bridge/clients`); wydanie tokenu wymaga ponownego potwierdzenia drugim składnikiem, wycofanie nie, bo ma być szybkie. O dodaniu komputera, wydaniu i wycofaniu tokenu dowiadują się wszyscy właściciele.
- Po incydencie najpierw wycofaj token, a dopiero potem wyłącz moduł: przy wyłączonym module adresów z tokenami nie ma, a token odzyska moc po jego włączeniu.
- „Od kiedy nie ma danych” to czas ostatniego odczytu źródła, także pustego. Zegar programu może się spieszyć, więc czas odczytu nigdy nie jest późniejszy niż przyjęcie paczki.

Przykład paczki i limity są w `shared/test-vectors/bridge-batch.json`. Czytają go testy programu i testy CRM, więc zmiana po jednej stronie zatrzymuje CI.

W fali 0 powstaje szkielet: usługa, kanał, paczki i atrapa źródła (`FakeSubiekt`). Prawdziwy odczyt dochodzi po próbie 0.8.

## 3. Próby: pytania, na które muszą odpowiedzieć

Każda próba działa wyłącznie na kopii albo koncie testowym przygotowanym przez Krystiana. Danych z próby nie commitujemy.

### 0.8 Subiekt GT: odczyt

1. Która wersja Subiekta i silnika bazy? Na którym komputerze stoi baza i czy jest stale włączony?
2. Z których tabel i widoków czytać kontrahentów, faktury sprzedaży z pozycjami, towary i faktury zakupu? Czy producent dopuszcza odczyt przez konto tylko do odczytu?
3. Ile jest kontrahentów, ilu ma NIP, ile jest podwójnych po NIP i po nazwie?
4. Jak są zapisane jednostki kupujące na cudzy NIP (nabywca i odbiorca)?
5. Ile trwa pełny odczyt i odczyt zmian z jednego dnia?
6. Po czym rozpoznać zmieniony rekord (data modyfikacji, numer wersji)?

### 0.9 Sfera: zapis dokumentów

1. Czy firma ma licencję na Sferę i w której wersji Subiekta działa?
2. Czy da się utworzyć na kopii bazy: jedno ZK, jedną fakturę zaliczkową do tego ZK, jedno WZ?
3. Czy automatyczna wysyłka do KSeF działa dla dokumentów utworzonych przez Sferę (bramka testowa)?
4. Który sposób liczenia VAT dają te dokumenty i czy kwoty zgadzają się z `shared/test-vectors/money-totals.jsonl`?
5. Co się dzieje przy towarze spoza kartoteki, przy dwóch magazynach (Rabka, Zakopane), przy seriach numeracji?
6. Czy WZ i faktura nie zdejmują tego samego towaru dwa razy?

Wynik „nie” w punkcie 1 albo 2 zmienia falę 3: zostaje droga awaryjna, w której CRM pokazuje gotowe dane, a człowiek przepisuje je do Subiekta.

### 0.10 SeKaFi: odczyt

1. Która wersja i gdzie jest baza (wersja 3 SQL używa Firebirda)?
2. Czy da się czytać bazę kontem tylko do odczytu, czy pozostaje eksport do CSV?
3. Skąd wziąć urządzenia z datami przeglądów?
4. Odpowiedź producenta (FISKAS) na trzy pytania: API albo import wykonanych przeglądów, zgoda na odczyt bazy, opis tabel.

Nie zapisujemy wprost do bazy SeKaFi. Program pilnuje dokumentów dla urzędu.

### 0.11 Poczta: jedna skrzynka testowa

1. Czy IMAP pozwala śledzić wątki (nagłówki `Message-ID`, `In-Reply-To`, `References`)?
2. Czy odpowiedź wysłana z Thunderbirda pojawia się w folderze wysłanych tak, żeby CRM ją zobaczył?
3. Ile trwa pierwsze pobranie skrzynki o rozmiarze zbliżonym do prawdziwej?
4. Czy CRM może działać bez usuwania i przenoszenia czegokolwiek w skrzynce?

### 0.12 KSeF: odczyt faktur zakupu

1. Jakim uprawnieniem i tokenem pobiera się faktury zakupu w środowisku testowym?
2. Czy pozycje faktury dają cenę zakupu i nazwę towaru w postaci nadającej się do dopasowania?
3. Jak rozpoznać tę samą fakturę przychodzącą z Subiekta, KSeF i maila? (zasada: po numerze KSeF, zapis raz)

### 0.13 Pliki hurtowni

1. Trzy prawdziwe pliki od Krystiana: jakie kolumny, waluty, netto czy brutto, kodowanie?
2. Czy układ pliku jednej hurtowni jest stały w czasie?
3. Ile pozycji ma poprawny EAN?

## 4. GUS

- Port `CompanyRegistry`, adapter do usługi BIR1, atrapa `FakeGus` z zapisanymi odpowiedziami.
- Klucz wydaje GUS po wniosku mailowym. Do tego czasu lokalnie i w testach działa atrapa, a ekran mówi „dane firmy uzupełnisz ręcznie”.
- Odpowiedź zapisujemy z datą. Nie odpytujemy ponownie częściej niż raz na dobę dla tego samego NIP.
- Niedostępność usługi nie blokuje zapisu klienta.

## 5. Zasady wspólne

- Jedna cena zakupu, a nie trzy. Ta sama faktura może przyjść z Subiekta, KSeF i maila. System rozpoznaje ją po numerze KSeF i zapisuje raz. W ofercie pierwszeństwo ma aktualny cennik hurtowni, a ostatni zakup jest obok do porównania.
- Każdy adapter ma limit czasu, ponawianie z odstępem i wyłącznik. Awaria usługi zewnętrznej nie zatrzymuje pracy w CRM.
- Wobec stron trzecich: mało zapytań, odstępy, bez obchodzenia zabezpieczeń. Do paneli hurtowni nie logujemy się bez pisemnej zgody hurtowni.
- Haseł klientów i haseł do hurtowni nie trzymamy w CRM. Są w menedżerze haseł, a w systemie jest tylko informacja, gdzie ich szukać.
- W czasie przełączenia formularze stron zapisują zapytanie u siebie i wysyłają kopię do systemu. Gdy system nie działa, nic nie ginie.

## 6. Panel napraw (prokomserwis.pl)

Decyzja: ADR 0017. Podstawa: rozpoznanie z 28.12.2026. Przed rozpisaniem epiku sprawdź aktualny kod panelu.

### Etapy

| Etap | Co dostają serwisanci | Co trzeba w panelu |
|---|---|---|
| 1. Przycisk | „Otwórz panel napraw” z CRM bez drugiego hasła | wymiana jednorazowego kodu na sesję: kod ważny 60 sekund, jednorazowy, powiązany z osobą, przekazany bez zapisu w adresie po wejściu |
| 2. Podgląd | tablica warsztatu dla Rabki i Zakopanego, naprawy na karcie klienta i w Strefie | konto techniczne tylko do odczytu; pole punktu przyjęcia; zdarzenia o zmianie naprawy |
| 3. Praca z CRM | zmiana etapu, zdjęcie, notatka, wydanie, odpowiedź klientowi | czynności w imieniu osoby, klucz idempotencji |

Zanim powstaną zdarzenia, CRM pyta o zmienione naprawy co minutę. Stan na ekranie ma zawsze godzinę ostatniego odczytu.

### Co jest w panelu dziś

- Lista i karta naprawy, zmiana etapu, notatki, zdjęcia, części, wyceny, protokoły i lista kontrolna są w API. Role: administrator, pracownik, klient. Przed etapem 1 sprawdzamy logowanie panelu według `21-bezpieczenstwo-od-startu.md`.
- Punkt przyjęcia (Rabka albo Zakopane) jest tylko tekstem w uwagach, więc nie da się po nim filtrować.
- Panel zna 21 etapów. Na tablicy CRM pokazujemy sześć: przyjęte, diagnoza, zgoda klienta, czeka na część, w naprawie, do odbioru. Mapowanie jest w jednym miejscu i ma test na każdy etap.

### Wiadomości z klientami napraw

| Zasada | Dlaczego |
|---|---|
| jeden wątek na naprawę, widoczny w obu programach | nikt nie odpisuje drugi raz |
| przypisanie: numer naprawy, potem nagłówki odpowiedzi, potem adres i telefon klienta | klienci często odpisują z innego adresu |
| niepewne trafia do „do przypisania” | żadna wiadomość nie ginie po cichu |
| system podpowiada szablon według etapu i treści, wysyła człowiek | mail nigdy nie wychodzi sam poza listą automatycznych |
| puste pole blokuje wysyłkę i jest nazwane | klient nie dostaje urwanego zdania |
| zgoda na wycenę z maila: człowiek potwierdza, zapisujemy treść i godzinę | to dowód zgody na koszt |
| po wysłaniu przypomnienie, gdy klient milczy 2 dni | sprawa nie ginie |
| kody i hasła do urządzeń tylko telefonem | nie zostają w poczcie |

Treści: 41 zaakceptowanych szablonów serwisu (28 własnych i 13 wspólnych) z repozytorium stron. Mają jedno źródło i numer wersji; panel i CRM je tylko czytają.

Wyceny napraw właściciel ma do podglądu. Zatwierdzanie ofert ich nie obejmuje.

Gdy naprawa się nie opłaca, przycisk na karcie naprawy tworzy ofertę na nowy sprzęt z danymi klienta i opisem starego urządzenia. Wydana przy ladzie jest szybką ofertą, przygotowana w biurze przechodzi przez właściciela.

Automatycznie wychodzą: potwierdzenie przyjęcia, wycena, gotowe do odbioru. System przygotowuje, a człowiek wysyła: część zamówiona, przypomnienie o wycenie, przypomnienie o odbiorze, prośba o opinię.
