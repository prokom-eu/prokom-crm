# 16. Otwarte kwestie

Pytania i braki, które czekają. Sesja Claude Code dopisuje tu każdą rzecz, na której stanęła. Jedna pozycja to jedna decyzja: opcje, rekomendacja, co blokuje. Rozstrzygnięta pozycja przechodzi do sekcji „Zamknięte” z datą i odpowiedzią.

## Do Krystiana: przed pierwszą sesją

| Nr | Pytanie | Opcje i rekomendacja | Blokuje |
|---|---|---|---|
| K1 | Kiedy przełączyć repozytorium na prywatne i na jakim planie | rekomendacja: przed próbą 0.8 (kopia Subiekta), najpóźniej przed pierwszymi prawdziwymi danymi; plan według `13-ci-cd-i-pr.md` §6 | 0.8 i produkcja |
| K2 | Przegląd ADR 0001–0012 | przeczytać dwanaście krótkich plików; zmienić to, z czym się nie zgadzasz | 0.1 |
| K3 | Kopia aplikacji ofert do wglądu | wskazać katalog z `prokom-oferty` albo pominąć | nic; przyspiesza 0.1 |
| K4 | Wzór numeru oferty i sprawy | propozycja: `BIZ/2027/01/014` i `S/2027/00123` | 1.4, 1.14 |
| K5 | Zysk w ofercie netto czy brutto | rekomendacja: netto (firma jest płatnikiem VAT); panel telefonów pokazywał brutto | 1.13 |
| K6 | „Instalacje: 24 godziny” na odpowiedź | zegarowe z pominięciem dni wolnych (następny dzień roboczy o tej samej porze) albo 24 godziny pracy (trzy dni robocze). Rekomendacja: następny dzień roboczy | 1.4 |
| K7 | Wysyłka oferty mailem w fali 1A | jedna skrzynka systemowa od razu albo kopiowanie treści do własnej poczty do fali 2. Rekomendacja: skrzynka systemowa, jeśli da się ją założyć w tydzień | 1.16 |
| K8 | Podpowiedź ceny w Szybkiej ofercie | propozycja: cena dająca minimalną marżę, zaokrąglona w górę do pełnych złotych brutto | 1.18 |
| K10 | Przedpłata 100% a dokumenty: sama faktura zaliczkowa czy także końcowa | potwierdzić z księgową. Na planszach `Proforma` i `Dokumenty` przyjąłem zaliczkę 50% i fakturę końcową po montażu | epik „proforma” (1B), „dokumenty zlecane Subiektowi” (3) |
| K11 | Test plansz z Pawłem i Kubą | pięć zadań na klikalnym projekcie (`prywatne/ekrany/README.md`), bez tłumaczenia; gdzie się zatrzymają, plansza wraca do poprawy | 0.6 (system wyglądu) może ruszyć wcześniej; wynik testu przed 1.3 |
| K12 | Adresy systemu i Stref | `system.pro-kom.eu` dla zespołu, `klient.pro-kom.eu` dla Stref, `staging-system.pro-kom.eu` do testów. Rekomendacja: tak zostawić | uruchomienie stagingu (0.15) |
| K14 | Prywatne notatki pracowników | czy notatki są szyfrowane kluczem osoby (nikt ich nie odzyska po utracie dostępu), czy zwykłe z zakazem podglądu i śladem w dzienniku. Rekomendacja: to drugie, z zasadą na piśmie dla zespołu | epik „Moje miejsce” (2) |
| K15 | Księgowość: osoba w firmie czy biuro zewnętrzne | od tego zależy, czy dostaje konto w panelu, czy samą paczkę dokumentów | epik „Koniec miesiąca” (4) |
| K13 | Pomiar zapasu na VPS | cztery polecenia z `20-wdrozenie-vps.md` §2, wynik porównać z progami | uruchomienie stagingu (0.15) |
| K17 | Limit kupiecki | skoro pełna oferta idzie przez właściciela, limit może być ostrzeżeniem widocznym przy decyzji zamiast osobnej zgody. Rekomendacja: ostrzeżenie | epik „Należności” (2) |
| K18 | Potwierdzenie wyjątków przez właściciela firmy | właściciel powiedział, że każda oferta idzie przez niego; Krystian podał wyjątki: lada bez zatwierdzania, wyceny napraw tylko do podglądu, wysłanie bez szefa z powodem. Rekomendacja: jedno „tak” właściciela przed krokiem 1.15 | 1.15 i 1.18 |
| K19 | Kto może wysłać bez szefa, gdy nie ma też Krystiana | nikt albo prowadzący linię. Rekomendacja: na start nikt; prowadzący dzwoni do klienta i umawia nowy termin | 1.15 |
| K21 | Zmiany w panelu napraw | pole punktu, jednorazowe logowanie, konto techniczne, zdarzenia. Backend panelu jest zamrożony i wymaga osobnej zgody | epik „przycisk do panelu napraw” (2) |
| K22 | Kogo naprawdę ogranicza zatwierdzanie ofert | `01` („Dla kogo”) mówi, że właścicielami systemu są szef i Krystian, a ta rola ma wszystkie prawa (`05` §2), także `offers.approve`. Wtedy Krystian zatwierdza sam w każdej chwili, a zastępstwo i „wysłanie bez szefa” z ADR 0016 niczego nie pilnują. (a) prawo zatwierdzania jako przełącznik przy osobie, wyjątek od „właściciel ma wszystko”, na start tylko szef; (b) Krystian dostaje inną rolę; (c) zostaje jak jest, a wyjątki są tylko zapisem. Rekomendacja: (a) | 1.15 |
| K23 | Powiadomienie szefa o ofercie, gdy nie ma otwartego systemu | licznik z `07` §3 (15 i 5 minut przed terminem) zakłada, że szef zobaczy powiadomienie w trasie, a powiadomienia na telefon są dopiero w fali 2 (`05` §9). (a) powiadomienia na telefon wchodzą razem z krokiem 1.15; (b) do fali 2 szef dostaje mail; (c) działa tylko przy otwartym systemie. Rekomendacja: (a), bo bez tego licznik często skończy się wysłaniem bez szefa | 1.15 |
| K24 | Linie a tabela „kto dostaje sprawy” | słownik zna cztery linie (`BIZNES`, `INSTALACJE`, `SOFTWARE`, `SKLEPY`), a tabela w `06` §2 ma sześć wierszy: osobno Serwis, sklep w Rabce i sklep w Zakopanem. (a) cztery linie, a sprawa linii `SKLEPY` ma dodatkowo punkt (Rabka, Zakopane) i rodzaj „serwis”; (b) sześć linii. Rekomendacja: (a), bo barwy PDF i proces zostają cztery | 1.4 |

## Do Krystiana: materiały do prób i danych

| Nr | Czego potrzeba | Do kroku |
|---|---|---|
| M1 | kopia bazy Subiekta, wersja programu, informacja, na którym komputerze stoi baza | 0.8 |
| M2 | potwierdzenie licencji na Sferę, dostęp do testowej bramki KSeF | 0.9 |
| M3 | wersja SeKaFi, kopia bazy albo eksport, odpowiedź producenta | 0.10 |
| M4 | testowa skrzynka pocztowa | 0.11 |
| M5 | dostęp do środowiska testowego KSeF | 0.12 |
| M6 | trzy prawdziwe pliki z hurtowni | 0.13 |
| M7 | klucz GUS (BIR1) | 1.2 |
| M8 | plik katalogu z prokombiznes.pl | 1.12 |
| M9 | trzy najlepsze oferty jako wzór stylu PDF (bez danych klientów w repozytorium: tylko układ) | 1.16 |

## Ustalenia firmy, które są ustawieniami w systemie

System działa na wartościach z `Setting`. Dane startowe mają je oznaczone „do ustalenia”, a pierwsza prawdziwa oferta wymaga ich wpisania.

| Nr | Ustawienie | Kto ustala |
|---|---|---|
| U2 | stawki Cennika usług: cena, koszt, czas | właściciel firmy |
| U3 | czasy obiecanej odpowiedzi dla linii. Godziny pracy ustalone 28.12.2026: poniedziałek–piątek 9:00–17:00 i te godziny liczą się do obietnic | właściciel firmy |
| U5 | etapy procesów czterech linii i proces dla instytucji | Krystian po przejściu ostatniej wygranej sprawy w każdej linii |
| U6 | ważność ofert według rodzaju towaru | Krystian |
| U7 | okres przechowywania danych, treść zgód | właściciel firmy z prawnikiem |
| U8 | treść obietnic w Strefie Biznes (na planszy `SB-Obietnica` są przykładowe) i czasy, które za nimi stoją | właściciel firmy |
| U9 | godziny zamówień w hurtowniach, dni dyżurów. Godziny sklepów ustalone 28.12.2026 (`06-klienci-sprawy.md` §2) | Krystian z zespołem |
| U10 | miesięczny limit kosztu AI (w planie 100 USD) | Krystian |

## Bezpieczeństwo: do rozstrzygnięcia

| Nr | Pytanie | Rekomendacja | Najpóźniej |
|---|---|---|---|
| B2 | Czy firma podlega ustawie o krajowym systemie cyberbezpieczeństwa z powodu usług IT dla firm? | sprawdzić z prawnikiem liczbę osób, obrót i rodzaj usług | styczeń 2027 |
| B3 | Kto robi zewnętrzny test bezpieczeństwa i za ile? | zebrać oferty w trakcie fali 1A | przed falą 2 |

## Zanim trafią prawdziwe dane

Lista bramek jest w `09-bezpieczenstwo-rodo.md` §1. Poza kodem zostają: serwer produkcyjny, kopie i próba odtworzenia, koperta awaryjna, umowa powierzenia przed AI, zewnętrzne testy bezpieczeństwa.

## Dopisane przez sesje

Format: `Nr · data · krok · pytanie · opcje · rekomendacja · co przyjąłem na razie`.

| Nr | Data · krok | Kwestia | Opcje i rekomendacja | Co przyjęto na razie |
|---|---|---|---|---|
| S1 | 27.12.2026 · 0.1 | CI nie startowało (`startup_failure`): organizacja dopuszczała tylko akcje GitHuba i zweryfikowanych twórców, a `pnpm/action-setup` do nich nie należy | **rozwiązane 27.12.2026**: `pnpm/action-setup@*` dopisane w ustawieniach Actions organizacji | CI działa |
| S2 | 27.12.2026 · 0.1 | Lokalny Node 24, a CI i `START-TUTAJ.md` mówią 22 | zostawić 22 w CI i dopuścić nowsze lokalnie albo przejść wszędzie na 24. Rekomendacja: 24 w osobnym PR (zmiana `.github/`) | `engines` dopuszcza oba |
| S3 | 27.12.2026 · 0.1 | `21-bezpieczenstwo-od-startu.md` §4 pokazuje polską nazwę testu, ADR 0008 każe pisać kod po angielsku | rekomendacja: nazwy testów po angielsku, od nadużycia; poprawić przykład w `21` | angielskie |
| S4 | 27.12.2026 · 0.1 | `guard.mjs` zatrzymuje polecenie, które ma nazwę pliku środowiska w treści zapisywanego pliku, a nie w ścieżce | zawęzić regułę albo zostawić. Rekomendacja: zostawić, bo fałszywy alarm kosztuje mniej niż dziura | pliki zapisane innym narzędziem |
| S5 | 27.12.2026 · 0.1 | `.env.example` jest zablokowany do odczytu razem z prawdziwymi plikami środowiska | Krystian sprawdza, czy ma porty 5441 (PostgreSQL) i 6381 (Redis), nazwę `TEST_DATABASE_URL` dla testów i `API_ORIGIN`; można też zdjąć blokadę dla samego przykładu | niesprawdzone |
| S6 | 27.12.2026 · 0.1 | Pierwszy `prod.py` trafia na listę „stop”, choć `15` §2 dopuszcza utworzenie nowego pliku | dodać `onlyExisting` przy `prod*.py` albo zostawić. Rekomendacja: zostawić | PR czeka na zgodę |
| S7 | 27.12.2026 · 0.1 | Do zrobienia w kroku 0.15 po przeglądzie bezpieczeństwa | wspólny Nginx nadpisuje `X-Forwarded-Proto` i `X-Real-IP`, a `gateway` przyjmuje je tylko od niego (bez `X-Real-IP` cała firma dzieli jeden limit prób logowania, a podrobiony omija limit); `DJANGO_SETTINGS_MODULE` ustawione w obrazie; `manage.py check --deploy` w skrypcie wdrożenia; dane osobowe w logach dostępu Nginx i gunicorn (parametry adresu); `API_ORIGIN` nieustawione w obrazie frontendu, za to ustawione `API_INTERNAL_ORIGIN` (adres `gateway` w sieci kontenerów, bez niego strony zgłaszają błąd); wspólny Nginx nadpisuje oba nagłówki także dla stron, nie tylko dla `/api`, bo serwer stron przekazuje je dalej; limit żądań także dla stron | zapisane, bez kodu |
| S8 | 27.12.2026 · 0.1 | `coverage --fail-under` liczy linie i gałęzie łącznie, a `11` §6 mówi o obu osobno | **rozwiązane w kroku 0.2**: `scripts/progi-pokrycia.mjs` | osobne progi dla domeny i pieniędzy |
| S9 | 27.12.2026 · 0.1 | `nightly.yml` uruchamia najnowszy `pip-audit` bez kwarantanny 7 dni; w `Makefile` jest już przypięty | nocny bieg ma wołać `make check-deps`. Rekomendacja: tak, w osobnym PR (zmiana `.github/`) | bez zmian |
| S10 | 27.12.2026 · 0.1 | `guard.mjs` nie zna `git -c core.hooksPath=…`, którym można pominąć blokadę `prywatne/` | dopisać regułę. Rekomendacja: tak, w osobnym PR (zmiana `.claude/hooks/`) | zakaz obowiązuje z `15` §3 |
| S11 | 27.12.2026 · 0.1 | Automatyczne scalanie włączone poza `pr-merge.mjs` (strona GitHuba, aplikacja) nie patrzy na etykiety. PR 3 i 4 z `czeka-na-krystiana` scaliły się tak po zielonym CI bez `zgoda-krystiana` | wymagane sprawdzenie, które jest czerwone, gdy PR ma `czeka-na-krystiana` bez `zgoda-krystiana`. Rekomendacja: tak, w osobnym PR (zmiana `.github/` i `infra/github/`) | Sprawdzenie `zgoda` działa: zielone po etykiecie, czerwone bez niej (PR 15 i 17). Nie jest jeszcze wymagane, więc nie zatrzymuje scalenia kliknięciem. Zostało: Krystian włącza regułę (`node scripts/ustaw-repo.mjs --regula --tak`) |
| S12 | 27.12.2026 · 0.2 | Godziny pracy firmy: czy są takie same w każdy dzień i czy sobota się liczy (razem z U3). Tabela `Setting` powstaje dopiero w kroku 0.5 | jedne godziny na wszystkie dni pracy albo osobne na każdy dzień. Rekomendacja: jedne, dopóki firma nie powie inaczej | jedne godziny i lista dni, od 28.12.2026 (krok 0.5) w `Setting`: 9:00–17:00, poniedziałek–piątek |
| S13 | 27.12.2026 · 0.2 | Progi pokrycia da się obniżyć w PR, który `pr-merge.mjs` uzna za `auto`: listy „stop” nie obejmują `scripts/progi-pokrycia.mjs`, `Makefile` ani progu w `backend/pyproject.toml` | dopisać skrypt progów do `infra/github/stop-paths.json`; dla `Makefile` i `pyproject.toml` pilnować samych linii z progiem, bo zmieniają się często. Rekomendacja: tak, w jednym PR z S11 | **rozwiązane 27.12.2026** (PR 13): progi są na liście „stop” |
| S14 | 27.12.2026 · 0.3 | KA2 i KA5 kroku 0.3 wymagają zapisu zdarzeń, a tabela `Event` powstaje dopiero w kroku 0.4 | osobna tabela `SecurityEvent` na jeden krok albo zmiana kolejności kroków. Rekomendacja: tabela, a krok 0.4 przepina `record_security_event` na dziennik | **rozwiązane 27.12.2026** (krok 0.4): historia logowań i dostępu jest w dzienniku, tabela `SecurityEvent` usunięta |
| S15 | 27.12.2026 · 0.3 | Ustawienie hasła pyta zewnętrzną usługę Have I Been Pwned (bezpłatna, bez konta, dostaje pięć znaków skrótu) | zostawić albo trzymać listę wycieków u siebie (kilkadziesiąt GB). Rekomendacja: zostawić | usługa włączona; serwer musi mieć wyjście do `api.pwnedpasswords.com` |
| S16 | 27.12.2026 · 0.3 | Do dokończenia z ekranem zarządzania osobami (1B) albo wcześniej przy stagingu (0.15) | polecenie, które zakłada pierwsze konto właściciela na serwerze; hasło tymczasowe z terminem i wymuszoną zmianą; sprzątanie starych wierszy `Throttle` i wygasłych sesji zadaniem okresowym (po 0.4) | zapisane, bez kodu |
| S17 | 27.12.2026 · 0.3 | `docs/21` §3 wymaga powiadomienia właścicieli o czynnościach wrażliwych (zmiana dostępu, wyzerowanie drugiego składnika), a powiadomienia powstają w kroku 0.5 | dopisać powiadomienie w kroku 0.5, razem z `Notification`. Rekomendacja: tak | **częściowo rozwiązane 28.12.2026** (krok 0.5): właściciele dostają powiadomienie w aplikacji. Kanał poza aplikacją: S38 |
| S18 | 27.12.2026 · 0.3 | Czerwony wynik CodeQL nie zatrzymuje scalenia: PR 10 wszedł na `main` z alertem `py/weak-sensitive-data-hashing` w `core/auth/infrastructure/pwned_passwords.py`. Alert jest fałszywy (SHA-1 to format usługi Have I Been Pwned, hasła zapisuje Argon2id), ale prawdziwy przeszedłby tak samo | Krystian zamyka alert na GitHubie jako fałszywy, a wynik CodeQL staje się wymagany. Rekomendacja: tak, razem z S11 i S13 (`infra/github/`) | Kod na `main` (PR 13). Zacznie działać razem z regułą z S11. Krystian zamyka alert nr 1 jako fałszywy |
| S19 | 27.12.2026 · 0.3 | Czego sprawdzenie `zgoda` nie wykryje: (1) kto nadał etykietę, bo Claude Code i Krystian pracują na tym samym koncie GitHuba; (2) zmian dopisanych do PR już po zgodzie; (3) osłabienia CI przez `scripts/zmiany.mjs` albo inne wiersze `Makefile`; (4) drugiego zadania o nazwie `zgoda` dodanego w `ci.yml`: nie sprawdziliśmy, który wynik GitHub wtedy uzna | osobne konto dla Claude Code; zdejmowanie `zgoda-krystiana` po nowym commicie; dopisanie `scripts/zmiany.mjs` do listy „stop”. Rekomendacja: osobne konto, gdy dojdą prawdziwe dane, reszta według uznania | pilnują tego zasady z `15` §2–3 |
| S20 | 27.12.2026 · 0.3 | `pr-merge.mjs` uruchomiony w worktree po zielonym CI scala PR, ale zgłasza błąd „Nie udało się włączyć automatycznego scalenia”, bo `gh` nie może lokalnie przełączyć się na `main` | po błędzie sprawdzać stan PR na GitHubie. Rekomendacja: tak, przy następnej zmianie tego skryptu (lista „stop”) | po takim komunikacie sprawdzić `gh pr view <nr> --json state` |
| S21 | 27.12.2026 · 0.4 | Dziennika nie da się poprawić ani wyczyścić, a dwa miejsca tego wymagają: scalanie kart mówi „zdarzenia przechodzą na kartę docelową” (`06` §1), a usuwanie danych osoby na żądanie i termin przechowywania są w `09` §2 | (1) oś czasu czyta też zdarzenia kart scalonych, wpisów nie przepisujemy; (2) w treści zdarzenia tylko identyfikatory i nazwy pól, bez danych osobowych; gdyby prawnik uznał to za mało, usuwa osobna czynność na koncie właściciela tabel. Przełączniki skrzynek (fala 2) mają mieć w `access.changed` identyfikator skrzynki, nie adres. Rekomendacja: tak, oba. Decyzja przed krokiem 1.1 | zasada (2) zapisana w `05` §3 |
| S22 | 27.12.2026 · 0.4 | Kolumna `Event.data_class` z `05` §3 potrzebuje klas danych, które powstają w kroku 0.5 | dodać ją w kroku 0.5; zdarzenia zapisane wcześniej dostają klasę „nigdy dla AI”. Rekomendacja: tak | **rozwiązane 28.12.2026** (krok 0.5) |
| S23 | 27.12.2026 · 0.4 | `guard.mjs` zatrzymuje też zapis testu, w którego treści jest polecenie usunięcia tabeli | zostawić. Rekomendacja: tak | przypadek pominięty; prawo usunięcia tabeli mają tylko właściciel tabeli i właściciel schematu, a oba przypadki wykrywa `check_database_account` i jego testy |
| S24 | 27.12.2026 · 0.4 | Krystian: własny plik środowiska z `DATABASE_URL` konta `prokom` trzeba zmienić na `prokom_app` (`make dev` zatrzyma się i powie to samo). `.env.example` nadal niesprawdzony (S5) | poprawić plik albo go usunąć: domyślne wartości wystarczą. Kto podaje własne adresy, podaje oba: `DATABASE_URL` i `DATABASE_OWNER_URL` tej samej bazy | – |
| S25 | 27.12.2026 · 0.4 | Nikt nie usuwa wpisów `IdempotencyRecord` (identyfikator wyniku i skrót danych, bez danych klienta) | zadanie, które codziennie usuwa wpisy starsze niż 7 dni; po tym czasie ten sam klucz wykona czynność od nowa. Rekomendacja: tak, razem z pierwszą czynnością klocka | wpisy zostają; żadna prawdziwa czynność jeszcze nie używa klucza |
| S26 | 27.12.2026 · 0.4 | Czynność, która niczego nie zmieniła (np. zapis tego samego telefonu), i tak musi zapisać zdarzenie, inaczej kończy się błędem | ekran nie wysyła zapisu bez zmian, a czynność zapisuje zdarzenie także wtedy. Rekomendacja: tak; wrócić do tego, gdy oś czasu zacznie się zaśmiecać | zdarzenie zawsze |
| S27 | 27.12.2026 · 0.4 | Drugie kliknięcie czeka na pierwsze bez limitu czasu, bo baza nie ma `lock_timeout` ani `statement_timeout`. Wiele kliknięć w powolną czynność zajmie procesy API | limity w ustawieniach połączenia i odpowiedź „spróbuj za chwilę”. Rekomendacja: tak, w kroku 0.15 (wdrożenie), razem z liczbą procesów | bez limitu |
| S28 | 27.12.2026 · 0.4 | Jak długo trzymać adresy IP nieudanych logowań (`LoginAddress`) | 90 dni, potem usuwa je zadanie okresowe; potwierdza Krystian z prawnikiem razem z innymi terminami (`09` §2). Rekomendacja: tak, zadanie przed pierwszymi prawdziwymi kontami. Konto aplikacji może te adresy zmienić (w dzienniku nie może): przy tym zadaniu odebrać mu `UPDATE` na tej tabeli | adresy zostają |
| S29 | 27.12.2026 · 0.4 | Reakcja, która pośrednio wywoła samą siebie (A → B → A), nie skończy się i zapełni dziennik, a nieudane od dni doręczenie widać tylko w logu | przed pierwszą prawdziwą reakcją: limit długości łańcucha, krótszy limit czasu dla reakcji łączącej się z siecią (dziś 10 minut na zadanie) i alarm po 10 nieudanych próbach. Rekomendacja: tak, w kroku z tą reakcją | zakaz opisany w `03` §5; żaden klocek nie ma jeszcze reakcji |
| S30 | 27.12.2026 · 0.4 | Kto ma dostęp do Redisa, może zatrzymać workery (zdalne sterowanie Celery jest domyślnie włączone) | w kroku 0.15: hasło i sieć tylko dla usług systemu, wyłączone zdalne sterowanie, o ile kontrola stanu go nie używa. Rekomendacja: tak | Redis tylko lokalnie |
| S31 | 28.12.2026 · 0.5 | Drobne rozjazdy po PR 25 | `04` §4 nadal mówi „sprawa otwarta zawsze ma opiekuna”, a `06` §2 dopuszcza „do wzięcia”; `04` §6 wymienia „rodzaj (pełna, szybka)” dwa razy; „progi” zostały w opisie ekranu `Ustawienia` (`17` §7) i w `.claude/rules/frontend.md`; ADR 0017 ma status „propozycja”, a K16 jest w zamkniętych. Rekomendacja: poprawić w kroku, który buduje dany klocek (1.4, 1.14), a status ADR 0017 potwierdza Krystian | bez zmian w tych plikach |
| S32 | 28.12.2026 · 0.5 | Klasa zdarzenia jest liczona przy zapisie, a dziennika nie da się poprawić. Pole oznaczone przez pomyłkę za nisko zostawi stare zdarzenia z niską klasą. To samo dotyczy klasy zapisanej przy pliku (`StoredFile.data_class`) | przed pierwszą osią czasu (krok 1.1): przy odczycie obowiązuje wyższa z dwóch klas, zapisanej i wynikającej z obecnej definicji. Rekomendacja: tak | treść zdarzenia nie wychodzi do AI wcale |
| S33 | 28.12.2026 · 0.5 | `fields_for_ai` pilnuje klas, ale nie prawa osoby do rekordu ani tego, że to jedyna droga do modelu AI | w kroku 1.11: dozwolone klasy wynikają z praw osoby, bramka nie przyjmuje surowych słowników, a test szuka obejść. Rekomendacja: tak | nikt jeszcze nie woła AI |
| S34 | 28.12.2026 · 0.5 | Modułów i ustawień firmy nie da się zmienić z ekranu przed ekranem Ustawień (1B). Do tego czasu zmienia je tylko programista, czynnością z konsoli serwera | zostawić tak do 1B: w fali 1A wszystkie moduły są włączone od początku. Rekomendacja: tak. Punkt API do zmiany będzie wymagał ponownego potwierdzenia, powiadomienia właścicieli i odmowy 4xx przy nieznanym module, nieznanym ustawieniu i liczbie z ułamkiem | czynności istnieją i zapisują zdarzenie |
| S35 | 28.12.2026 · 0.5 | Wyłączony moduł znika z menu i z API, ale jego reakcje na zdarzenia, zadania w tle i czynności wołane przez AI działają dalej. `21` §7 liczy na wyłączenie modułu jako sposób zatrzymania włamania | przed krokiem 1.11 bramka AI odmawia czynności wyłączonego modułu, a reakcje zostają, bo zgubione zdarzenie to luka w danych. Rekomendacja: tak | żaden klocek ani AI jeszcze nie istnieje |
| S36 | 28.12.2026 · 0.5 | Każde żądanie zalogowanej osoby przedłuża sesję. Licznik powiadomień odpytywany w tle trzymałby otwartą sesję przy pustym biurku | w kroku 0.6 panel odświeża licznik po powrocie do okna i po czynności, bez odpytywania w tle. Rekomendacja: tak | panel jeszcze nie pyta o powiadomienia |
| S37 | 28.12.2026 · 0.5 | Nikt nie usuwa starych powiadomień (razem z S25) | przeczytane usuwać po 90 dniach, a nieprzeczytane po roku, zadaniem nocnym, które powstanie z S25. Rekomendacja: tak | tabela rośnie powoli, lista pokazuje 50 najnowszych |
| S38 | 28.12.2026 · 0.5 | Ostrzeżenie o zmianie dostępu żyje tylko w aplikacji. Kto przejął konto właściciela, może je oznaczyć jako przeczytane i wyłączyć drugiego właściciela, a ten dowie się dopiero po odzyskaniu konta | przed ekranem osób i ustawień (1B) wysyłać takie ostrzeżenia także mailem do wszystkich właścicieli, również do właśnie wyłączonego. Rekomendacja: tak | zmiany dostępu nie mają jeszcze punktu API; godzina przeczytania jest widoczna na liście |
| S39 | 28.12.2026 · 0.5 | `notify` ufa autorowi reakcji, że wybrał osoby, które widzą rekord. Pomyłka klocka pokaże tekst osobie bez prawa | przy pierwszym klocku z powiadomieniem (1.1) dodać pomocnika, który odsiewa odbiorców przez `record_rules`, i test „wzmianka osoby bez dostępu nic nie tworzy”. Rekomendacja: tak | jedyne reakcje piszą do właścicieli i do osoby, której konta dotyczą |
| S40 | 28.12.2026 · 0.5 | Pliki leżą poza bazą, więc kopia samej bazy nie wystarczy. Kontener tylko do odczytu potrzebuje też zapisywalnego miejsca na pliki i na wysyłkę w toku | w kroku 0.15: osobny wolumen dla `FILES_ROOT` i katalogu tymczasowego, pliki w `backup.sh` i w próbie odtworzenia, limit wielkości żądania w Nginx (21 MB dla `/api/v1/files`, mniej dla reszty) oraz liczby połączeń i żądań z jednego adresu, serwer aplikacji tylko WSGI, w obrazie backend nie leży wprost w katalogu głównym (`/app/backend`, bo kontrola `FILES_ROOT` uznaje katalog nad nim za kod). Rekomendacja: tak | serwera jeszcze nie ma |
| S41 | 28.12.2026 · 0.5 | Awaria w ostatniej chwili (między zapisem treści a zatwierdzeniem w bazie) zostawia treść bez rekordu, a przerwany proces plik `tmp*`. Nikt do niej nie dojdzie, ale zajmuje miejsce i może zawierać dane osobowe | zadanie nocne razem z S25: usuwa pliki `tmp*` i treści starsze niż doba, na które nie wskazuje żaden `StoredFile`. Ponowny zapis tej samej treści odnawia jej datę, więc sprzątanie nie trafi na świeży plik. Rekomendacja: tak | – |
| S42 | 28.12.2026 · 0.5 | Plik nie jest sprawdzany pod kątem wirusów. PDF ze szkodliwą treścią przejdzie, bo typ się zgadza | przed plikami od osób spoza firmy (poczta, Strefa) zdecydować o skanerze na serwerze. Rekomendacja: ClamAV, jeśli zmieści się w pamięci VPS | pliki dodają tylko zalogowani pracownicy |
| S43 | 28.12.2026 · 0.5 | Pobranie pliku nie ma limitu ani śladu. Skradziona sesja może po cichu pobrać wszystko, co ta osoba widzi | przed pierwszą listą plików (klocek Klienci) zapisywać pobrania i ostrzegać przy nietypowej liczbie. Rekomendacja: tak | żaden klocek nie ma jeszcze plików, a adres pliku trzeba znać |
| S44 | 28.12.2026 · 0.5 | Szukanie po ukrytym polu zdradza je samym trafieniem: osoba bez prawa do cen wpisuje nazwę hurtowni i widzi, których ofert dotyczy | w kroku 1.10 test w `tests/security/`, który dla każdego źródła szuka wartości pola wewnętrznego i nie dostaje nic. Rekomendacja: tak | zasada zapisana w `05` §9, żadnego źródła jeszcze nie ma |
| S45 | 28.12.2026 · 0.5 | Uwagi o ekranach (`Feedback`) nie mają terminu usunięcia, a ktoś może wpisać w nich nazwisko klienta | usuwać po odbiorze fali, najpóźniej po roku, tym samym zadaniem nocnym co S25. Rekomendacja: tak | treść jest poufna i nie ma punktu API do czytania |
| S46 | 29.12.2026 · 0.6 | PR 36 (osobiste ustawienia) zmienia pliki z listy „stop”: dwa testy bezpieczeństwa, `core/auth/api/sessions.py` i `seed_demo.py` | zgoda albo uwagi. Rekomendacja: zgoda. Nowy adres jest tylko dla własnego konta, pytanie serwera strony nie przedłuża sesji (podrobiony nagłówek może ją tylko skrócić), konta ćwiczebne powstają tylko w lokalnej bazie projektu | PR czeka na `zgoda-krystiana`; części C i D powstają na jego gałęzi |
| S47 | 29.12.2026 · 0.6 | Plansza `L-Zespol` ma „Klucz dostępu” obok hasła, a API przyjmuje klucz dopiero po haśle (`05` §1) | (a) zostaje klucz jako drugi krok; (b) wejście samym kluczem, bez hasła. Klucz potwierdzony PIN-em albo odciskiem to już dwa składniki, więc (b) jest bezpieczne i szybsze, ale wymaga zmiany w `core/auth` (lista „stop”). Rekomendacja: (b) jako osobny mały krok po 0.6 | (a): klucz w drugim kroku |
| S48 | 29.12.2026 · 0.6 | Nie ma planszy ekranu konta pracownika, a bez niego nikt nie doda klucza dostępu ani nie wyda nowych kodów | dorysować planszę albo zostawić prosty ekran. Rekomendacja: zostawić do odbioru fali 1A | prosty ekran `/konto`: klucze, kody zapasowe, wylogowanie |
| S49 | 29.12.2026 · 0.6 | Polityka skryptów strony jest w `frontend/src/proxy.ts` i `frontend/src/shared/security/`, a tych plików nie ma na liście „stop”, więc jej osłabienie scaliłoby się bez zgody | (a) dopisać oba miejsca do `infra/github/stop-paths.json`; (b) zostawić, bo polityki pilnują testy. Rekomendacja: (a) | bez zmian; pilnują testy `proxy.test.ts` i `headers.test.ts` |
| S50 | 29.12.2026 · 0.6 | Plansza `Stany` ma „Poproś Krystiana” przy braku prawa, a taki ekran potwierdza, że coś istnieje | (a) jeden komunikat dla złego adresu i braku prawa; (b) prośba o dostęp tam, gdzie osoba wie o ekranie z menu. Rekomendacja: (a), a (b) dopiero z ekranem uprawnień | (a) |
| S51 | 29.12.2026 · 0.6 | Plansza `Stany` obiecuje przy braku internetu „Trzy zmiany czekają i wyślą się same”, a kolejki zmian nie ma | kolejkę daje Szybki zapis (1.8). Do tego czasu pasek mówi, że zapisywanie wróci z siecią | bez obietnicy kolejki |
| S52 | 29.12.2026 · 0.6 | Strefa klientów i panel mają ten sam adres, więc ciasteczko pracownika idzie także ze strony Strefy | (a) osobna domena dla Strefy; (b) jeden adres, rozdzielony układem, regułą importu i CSP. Rekomendacja: (a), do decyzji przed falą 3, bo wtedy w Strefie pojawią się treści od klientów | (b), dopóki Strefa jest pustą stroną |
| S53 | 29.12.2026 · 0.6 | Reguła rozdzielająca Strefę od panelu (`frontend/eslint/zones.mjs`) nie jest na liście „stop” | dopisać ją razem z plikami z S49 | zmianę reguły prowadzący traktuje jak „stop” |
| S54 | 29.12.2026 · 0.7 | Żaden krok planu nie ma instalatora programu w firmie, a to on powinien ustawić usługę Windows, prawa do pliku z tokenem i sprawdzić szyfrowanie dysku | dopisać krok przed pierwszym prawdziwym odczytem (po 0.8, przed 1.2). Rekomendacja: tak | program działa tylko z `--practice`, więc prawdziwych danych na tym komputerze nie ma |
| S55 | 29.12.2026 · 0.7 | Nocne sprawdzenie podatności i Dependabot nie obejmują bibliotek programu w firmie (`agent/`), bo zmiana wymaga `.github/` | dopisać `agent` w `nightly.yml` i `dependabot.yml`. Rekomendacja: tak, razem z S49 i S53 w jednym PR | `make check-deps` sprawdza je ręcznie; działające zależności są dwie |
| S56 | 29.12.2026 · 0.7 | Jak długo program trzyma paczkę, której CRM nie przyjął | 30 dni. Krócej: mniej danych na dysku; dłużej: więcej czasu na aktualizację | 30 dni w `KEEP_REFUSED`; po tym czasie paczka znika, a źródło jest czytane od początku |
| S57 | 29.12.2026 · 0.7 | Poczekalnia trzyma surowe kopie danych klientów i nie ma terminu usunięcia. Usunięcie karty klienta jej nie obejmie | w kroku 1.2: usuwać rekord po przyjęciu go przez klocek, a resztę zadaniem nocnym po ustalonym czasie. Rekomendacja: 30 dni | poczekalnia ma tylko zmyślone dane; treść ma klasę „nigdy dla AI” |
| S58 | 29.12.2026 · 0.7 | Czy wpuszczamy do systemu programy z tokenem (PR #43) | etykieta `zgoda-krystiana` na PR #43. Rekomendacja: tak; token otwiera jeden adres, który tylko przyjmuje dane | PR czeka, program w firmie nie ma dokąd wysyłać |
| S59 | 29.12.2026 · 0.7 | Co domknąć przed pierwszymi prawdziwymi danymi z firmy: limit paczek na komputer na godzinę (skradziony token może zapełniać bazę i dziennik), prawo `bridge.deliver` tylko dla automatu (dziś ma je też właściciel, choć żaden adres mu na to nie pozwala), tokeny w kwartalnym przeglądzie dostępów, pliki `core/api/{checks,machines,public_endpoints}.py` na liście „stop” | zrobić pierwsze dwa w kroku 1.2, dwa ostatnie w PR z S49 i S53. Rekomendacja: tak | w poczekalni są tylko zmyślone dane |
| S60 | 29.12.2026 · 1.1 | Jak długo można cofnąć scalenie kart: plansza `Duplikaty` mówi o 30 dniach, plan o następnej zmianie karty | zostaje plan. Rekomendacja: tak; po zmianie karty nie wiadomo, do której z dwóch firm ta zmiana należy | cofnięcie działa do następnej zmiany karty docelowej; tekst na ekranie w kroku 1.3 będzie mówił to samo |

## Zamknięte

| Data | Kwestia | Odpowiedź |
|---|---|---|
| 26.12.2026 | nazwa repozytorium | `prokom-crm` |
| 26.12.2026 | zespół startowy | Krystian, szef, Paweł, Kuba; od 28.12.2026 także Piotr (sklep i serwis w Zakopanem) |
| 26.12.2026 | jedna aplikacja czy mikroserwisy | jedna aplikacja z klocków (ADR 0001) |
| 26.12.2026 | faktury | system zleca, Subiekt wystawia; próba w kroku 0.9 |
| 27.12.2026 | serwer | obecny VPS firmy także dla produkcji z prawdziwymi danymi; osobne stosy i wzmocnienie serwera (ADR 0010, `20-wdrozenie-vps.md` §8) |
| 27.12.2026 | wygląd | pierwsza wersja z kreską ze szczytami; zastąpiona 28.12.2026 |
| 28.12.2026 | wygląd | nowy wygląd z osobistymi ustawieniami (`17-wyglad.md`, ADR 0013) |
| 28.12.2026 | konta klientów | zaproszenie jako główna droga, bez haseł nadawanych przez pracownika (ADR 0014) |
| 28.12.2026 | pasek u góry | reguły bez AI (`22-pasek.md`, ADR 0015) |
| 28.12.2026 | zgoda na ofertę (U1) | pełna oferta przechodzi przez właściciela, bez progów; lada od razu; zastępuje Krystian (ADR 0016) |
| 28.12.2026 | wyceny napraw | właściciel ma podgląd, nie zatwierdza |
| 28.12.2026 | naprawa nieopłacalna | jednym kliknięciem powstaje oferta na nowy sprzęt z danymi klienta |
| 28.12.2026 | kto dostaje sprawy linii (U4) i godziny sklepów | tabela w `06-klienci-sprawy.md` §2 |
| 28.12.2026 | naprawy a CRM (K16) | panel napraw zostaje źródłem (ADR 0017, propozycja) |
| 27.12.2026 | norma bezpieczeństwa | OWASP ASVS 5.0 poziom 2, od kroku 0.1 (ADR 0012, `21-bezpieczenstwo-od-startu.md`) |
| 27.12.2026 | autonomia Claude Code | zgoda na PR, naprawy i scalanie w granicach `15-praca-autonomiczna.md` |
