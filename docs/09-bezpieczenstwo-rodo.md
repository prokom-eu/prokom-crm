# 09. Bezpieczeństwo i dane osobowe

System będzie trzymał dane klientów, marże, a później maile i czas pracy. Błąd tutaj kosztuje najwięcej. Ten dokument jest na liście „stop”: zmienia go tylko PR z decyzją Krystiana.

Zasady prawne (okres przechowywania, treść zgód, umowa powierzenia, regulamin Strefy) wymagają potwierdzenia przez prawnika. Kod przygotowuje mechanizmy, a nie rozstrzyga prawa.

Norma i podział na kroki: ADR 0012 i `21-bezpieczenstwo-od-startu.md`.

## 1. Bramki przed prawdziwymi danymi

Żadne prawdziwe dane nie trafiają do systemu, dopóki wszystkie punkty nie są spełnione. Sprawdza je Krystian, nie Claude Code.

| Nr | Wymaganie | Kto |
|---|---|---|
| 1 | repozytorium przełączone na prywatne (na początku jest publiczne, ADR 0011) | Krystian |
| 2 | drugi składnik logowania dla wszystkich pracowników | kod (krok 0.3) |
| 3 | dziennik zdarzeń i zapis każdego eksportu | kod (kroki 0.4, 1.x) |
| 4 | kopie bazy poza serwerem i wykonana próba odtworzenia | Krystian |
| 5 | ustalony okres przechowywania danych i usuwanie na żądanie | Krystian z prawnikiem, potem kod |
| 6 | automatyczny test, że żadna odpowiedź dla klienta nie zawiera ceny zakupu, marży ani notatki | kod (krok 1.16) |
| 7 | osobny serwer produkcyjny albo świadoma, zapisana decyzja (ADR), że na start wystarczy wspólny: ADR 0010 (wspólny VPS), ważny tylko przy spełnionych warunkach | Krystian |
| 8 | koperta awaryjna: szef ma dostęp do serwera, haseł i kopii; druga osoba z dostępem awaryjnym | Krystian i szef |
| 9 | ustalone: ile godzin przerwy i ile utraconych danych firma zniesie | Krystian |
| 10 | przełącznik `liveData` w `infra/github/stop-paths.json` ustawiony na `true` | Krystian |

Przed pocztą i płacami (fala 2): mniejszy zewnętrzny test bezpieczeństwa. Przed Strefą dla wszystkich firm: pełny test, regulamin i informacja o przetwarzaniu danych.

## 2. Zasady w kodzie

### Dostęp

- Uprawnienia sprawdza rdzeń przy każdej czynności i każdym zapytaniu. Ekran niczego nie zabezpiecza.
- Odmowa także wtedy, gdy ktoś zna identyfikator. Listy filtrują wyniki tą samą regułą co pojedynczy rekord.
- Konta klientów są oddzielone od kont pracowników: osobny model, sesja, ścieżka API i kod logowania.
- Publiczne linki (podgląd oferty) używają losowych tokenów z terminem ważności. Token nie daje dostępu do niczego poza jedną ofertą.
- Każda zmiana dostępu zapisuje zdarzenie.

### Dane

- Każde pole z danymi osobowymi albo handlowymi ma klasę danych (`05-rdzen.md` §5).
- Cena zakupu, zysk, marża, narzut, hurtownia, notatki wewnętrzne i „jak z nim rozmawiać” nigdy nie trafiają do Strefy, PDF, oferty z linku ani maila do klienta.
- Haseł klientów, haseł do urządzeń i loginów do hurtowni nie przechowujemy. W systemie jest tylko informacja, gdzie ich szukać.
- Eksport danych wymaga osobnego prawa, zostawia zdarzenie z zakresem i liczbą rekordów.
- Usunięcie danych osoby na żądanie to czynność ze śladem: usuwa dane osobowe, zostawia dokumenty wymagane przepisami i zapis, że usunięcie wykonano.
- Dane mają cel i termin przechowywania. Pole terminu istnieje od początku; wartości ustala Krystian z prawnikiem.

### Logi i błędy

- Logi strukturalne bez danych osobowych. Telefon i e-mail są maskowane. Treść maili, notatek i plików nie trafia do logów.
- Komunikat błędu dla użytkownika nie ujawnia, czy rekord istnieje, jeśli użytkownik nie ma do niego prawa.
- Narzędzie do zbierania błędów (Sentry) dostaje zdarzenia po wycięciu danych osobowych.

### Wejście od obcych

- Pliki: lista dozwolonych typów, limit rozmiaru, nazwa nadawana przez system, treść nigdy nie jest wykonywana ani wyświetlana jako HTML.
- Import arkuszy: wartości zaczynające się od `=`, `+`, `-`, `@` są traktowane jako tekst (ochrona przed formułami w eksporcie).
- Treść maila, pliku i notatki z zewnątrz to dane, nie polecenie. Dotyczy też AI (`10-ai-fundament.md` §4).
- Zapytania do bazy tylko przez ORM albo parametry. Szablony z automatycznym kodowaniem.

### Sekrety i konfiguracja

- Sekrety tylko w środowisku. W repozytorium jest wyłącznie `.env.example` bez wartości.
- `make check-secrets` biegnie w każdym PR.
- Ustawienia produkcyjne: bez trybu debug, z nagłówkami bezpieczeństwa (HSTS, CSP, `X-Content-Type-Options`), ciasteczka `Secure`.
- Claude Code nie czyta plików `.env`, nie łączy się z serwerami i nie wdraża. Wdrożenie robi CI po tagu, uruchamiane przez Krystiana.

### Zależności

- Nowa zależność wymaga uzasadnienia w PR: po co, kto ją utrzymuje, jaka licencja.
- Instalujemy tylko z plików blokady. Nocne sprawdzenie podatności zakłada zgłoszenie.
- Obcych skilli, hooków i serwerów MCP dla Claude Code nie instalujemy bez przeczytania ich kodu: instalator uruchamia obcy kod na komputerze z dostępem do repozytorium.

## 3. Czego nie wolno wkładać do tego repozytorium

- Prawdziwych danych klientów, pracowników i hurtowni: w testach, danych ćwiczebnych, zrzutach ekranów, przykładach w dokumentacji i promptach.
- Kopii baz Subiekta i SeKaFi, wyciągów bankowych, cenników hurtowni z cenami zakupu.
- Adresów serwerów, opisów dostępów, wyników audytów bezpieczeństwa i list znalezionych luk. Takie dokumenty trzymamy poza repozytorium kodu, w miejscu dostępnym tylko dla właścicieli systemu.
- Tokenów, kluczy i haseł, także „testowych”, jeśli działają gdziekolwiek poza komputerem dewelopera.

Dane ćwiczebne (`make seed`) są zmyślone: nazwy firm, osoby, telefony z puli testowej, NIP-y z poprawną sumą kontrolną, które nie należą do prawdziwych firm z okolicy.

## 4. Ciągłość działania

Gdy cała firma jest w jednym systemie, awaria dotyczy wszystkiego. Kod ma to ułatwić:

- pełny eksport danych w zwykłym formacie, żeby firma nie była uwięziona w systemie (fala 1B),
- lista wizyt i telefonów na dziś dostępna w telefonie bez serwera (z kalendarzem, fala 2),
- Subiekt i kasa działają niezależnie: sklep sprzedaje także przy awarii CRM,
- każda integracja ma wyłącznik i nie zatrzymuje reszty.

Kopie, próby odtworzenia, serwer i monitoring to zadania Krystiana poza tym repozytorium.

## 5. Kto co sprawdza

| Co | Kiedy | Kto |
|---|---|---|
| subagent `security-reviewer` | każdy PR z kodem; dokładniej przy logowaniu, uprawnieniach, kontach klientów, wyjściach dla klienta, plikach, AI i danych osobowych | Claude Code |
| testy fundamentu i testy zakazanych pól | każdy PR | CI |
| przegląd zmian z listy „stop” | przed scaleniem | Krystian |
| zewnętrzny test bezpieczeństwa | przed falą 2 i przed Strefą dla wszystkich | firma zewnętrzna |
