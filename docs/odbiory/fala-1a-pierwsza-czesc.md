# Odbiór: fala 1A, pierwsza część (Klienci, Sprawy, Szybki zapis, Dziś, pasek)

Stan na 31.12.2026, gałąź z całym krokiem 1.10.

**Gotowe do sprawdzenia z zastrzeżeniami:** nie ma danych z GUS ani importu z Subiekta (krok 1.2), a zapisane widoki spraw (krok 1.6) czekają w osobnym PR #64. Część jest odebrana dopiero, gdy Krystian przejdzie listę kliknięć i zapisze uwagi. Do tego czasu kroki 1.17 i 1.18 nie ruszają.

## 1. Jak sprawdzić w 10 minut

### Przygotowanie (raz, tego samego dnia)

Terminy w danych ćwiczebnych liczą się od chwili `make seed`, więc potrzebna jest pusta baza i najlepiej godziny pracy. PowerShell, w katalogu repozytorium, w jednym oknie:

```powershell
docker exec prokom-crm-dev-postgres-1 createdb -U prokom odbior_1a
$env:DATABASE_URL = "postgres://prokom_app:prokom_app@127.0.0.1:5441/odbior_1a"  # pragma: allowlist secret
$env:DATABASE_OWNER_URL = "postgres://prokom:prokom@127.0.0.1:5441/odbior_1a"  # pragma: allowlist secret
make migrate
make seed
make dev
```

Panel: `http://localhost:3000`. Konto szefa: `szef@example.test`, handlowca: `handlowiec@example.test`. Hasło jest w `backend/core/auth/management/commands/seed_demo.py`. Przy pierwszym logowaniu system każe dodać konto do aplikacji z kodami w telefonie.

### Kliknięcia (konto szefa)

| # | Zrób | Powinno być |
|---|---|---|
| 1 | Zaloguj się | Ekran „Dziś”: duża karta najpilniejszej rzeczy, niżej kolejka. Im wyżej, tym pilniej |
| 2 | Przy „Kasa fiskalna nie łączy się z terminalem” naciśnij „Biorę” | Sprawa jest Twoja, a przycisk zmienia się na „Klient dostał odpowiedź” |
| 3 | Ctrl K, wpisz `zloty rogl` | „Piekarnia Złoty Rogal”, mimo literówki i braku polskich znaków |
| 4 | Wpisz `modrzew` | Dwaj różni klienci: Zakopane i Rabka-Zdrój |
| 5 | Wpisz `przypomnij piekarnia jutro o 9` i Enter | Najpierw propozycja z terminem (i słowem „święto”, gdy jutro jest wolne), po Enterze „Dodane: …” |
| 6 | Naciśnij „Cofnij” | „Zadanie cofnięte” i zadania nie ma na liście |
| 7 | Wpisz `1200 netto` | Kwota brutto i VAT; Enter kopiuje |
| 8 | Sprzedaż → Klienci → „Sprawdź karty” | „Warsztat Samochodowy Szósty Bieg” i „Szósty Bieg Adam Zębatka”: ten sam NIP, telefon i e-mail |
| 9 | „To ta sama, połącz karty” | „Karty połączone”. W pasku `Zebatka` znajduje już jedną kartę |
| 10 | Otwórz sprawę „Wymiana kas w trzech punktach” | Pełna karta: etapy, następny krok, komentarze, zadanie, obietnica |
| 11 | Otwórz „Tonery i serwis drukarek dla szkoły”, naciśnij etap „oferta” | Okno „Zmień etap” mówi, czego brakuje: „Dodaj NIP klienta” |
| 12 | „Szybko”, wpisz jedno zdanie, zapisz | Szkic jest w „Do uzupełnienia” |
| 13 | Przy szkicu „Dokończ”, wybierz „Sprawa” i linię | Powstaje sprawa z numerem |
| 14 | Na „Dziś” zmień „Czyj dzień” na „Hubert Ćwiczebny” | Dzień handlowca; na górze „Bramki wejściowe na karnety” |

Punkty 1–12 (bez samego zapisu szkicu) przeszedł program na świeżej bazie z `make seed`. Zapis, dokończenie szkicu i „Biorę” na telefonie sprawdza e2e `from-draft-to-day.spec.ts`. Punkt 14 sprawdza test `test_the_day_of_both_people_looks_like_an_ordinary_one`.

### Na prawdziwym telefonie (tego nie sprawdziłem)

- Szybki zapis w trybie samolotowym i powrót sieci.
- `zadzwoń do Zębatki` w pasku pod lupą: ma się otworzyć wybieranie numeru. Numer jest zmyślony, więc nie dzwoń.

## 2. Wyniki

| Sprawdzenie | Wynik |
|---|---|
| `make check-backend` | 3178 testów przeszło, 1 pominięty, pokrycie 99% |
| `make check-frontend` | 1096 testów przeszło |
| `make check-api-contract`, `check-secrets`, `check-workflows` | bez błędów |
| `make e2e` na bazie z danymi ćwiczebnymi | 63 z 63 |

`make check` uruchomiłem częściami, jedna po drugiej, na tej samej wersji kodu.

## 3. Kryteria kroku 1.10

| KA | Dowód | Wynik |
|---|---|---|
| 1. Literówki, bez polskich znaków, bez rekordów bez prawa | `apps/customers/tests/test_search.py`, `tests/security/test_search_isolation.py` | spełnione |
| 2. Ścieżki e2e 2 i 3 | `e2e/from-draft-to-day.spec.ts`, `e2e/customers.spec.ts` | ścieżka 2 spełniona; **ścieżka 3 bez GUS**, nazwę firmy wpisuje człowiek |
| 3. Dane ćwiczebne | `apps/today/tests/test_seed_day.py`: 34 klientów, 45 spraw, 12 szkiców | spełnione |
| 4. Raport | ten plik | spełnione |
| 5. Przypadki z `commands.jsonl` | `core/command/tests/test_sentence.py` | spełnione dla poleceń oznaczonych krokiem 1.10 |
| 6. Ta sama odpowiedź bez prawa i bez klienta, nic w logach | `tests/security/test_bar_commands.py` | spełnione |
| 7. Zapis po Enterze, „Cofnij” | `command-bar/__tests__/orders.test.tsx`, `e2e/search.spec.ts` | spełnione |

## 4. Co powstało

| Krok | PR | Stan |
|---|---|---|
| 1.1 Klienci: model | #45, #46 | scalone |
| 1.2 GUS i import | brak | do zrobienia, potrzebuje danych od Krystiana |
| 1.3 Klienci: ekrany | #55, #57 | scalone; KA 1 zamknie krok 1.2 |
| 1.4 Sprawy: model | #52, #53 | scalone |
| 1.5 Zadania, obietnice | #54, #56 | scalone |
| 1.6 Sprawy: widoki | #64 | czeka na zgodę |
| 1.7 Szybki zapis: szkice | #65, #66, #67 | czeka na zgodę |
| 1.8 Szybki zapis: ekran | #71, #73, #74 | po 1.7 |
| 1.9 Dziś | #75, #79 | #75 czeka na zgodę |
| 1.10 Pasek, dane, odbiór | #81, #82, #83, #84, #85, #86 | #81, #83 i #84 czekają na zgodę |

## 5. Czeka na decyzję

Pytania z opcjami i rekomendacją są w `docs/16-otwarte-kwestie.md`: S81 (Szybki zapis dla sprzedawcy), S82 (nagranie w szkicu), S84 (zdjęcia ze szkicu w sprawie), S85 (godziny przypomnień), S86 (otwieranie panelu bez zasięgu), S87 (jak długo leżą niewysłane zapisy), S88 (tekst szkicu po dokończeniu), S90 (ślad po telefonie), S95 (wyjątek dla danych ćwiczebnych).

## 6. Ryzyka i dług

- Powiadomienia powstają na serwerze, ale panel jeszcze ich nie pokazuje (S36). Do czasu tego ekranu liczy się „Dziś”.
- Szukanie i polecenia nie mają limitu zapytań na osobę (S89). Trzeba go dodać przed wejściem do sieci publicznej, w kroku 0.15.
- „Mija termin obiecanej odpowiedzi” widać na ekranie „Dziś”, ale nie ma jeszcze powiadomienia (S71).
- Panel otworzy się bez zasięgu tylko wtedy, gdy był już otwarty (S86).
- Dane ćwiczebne starzeją się razem z bazą (S96).

## 7. Czego nie sprawdziłem

- Prawdziwego telefonu: dzwonienia, aparatu i trybu samolotowego.
- Pracy kilku osób naraz na jednym serwerze: programu nie ma jeszcze na żadnym serwerze.
- Czasów CI całej fali: policzy je odbiór fali 1A po scaleniu.
