# 21. Bezpieczeństwo od pierwszego kroku

Decyzja: ADR 0012. Zasady ogólne i bramki przed prawdziwymi danymi: `09-bezpieczenstwo-rodo.md`. Ten dokument mówi, **w którym kroku** powstaje zabezpieczenie i **jaki test** go pilnuje.

Żaden system nie jest całkowicie odporny na ataki. Cel ma cztery części: atak jest trudny, włamanie do jednego miejsca nie otwiera reszty, zauważamy je szybko, a dane da się odtworzyć.

## 1. Przed kim się bronimy

| Zagrożenie | Główna obrona |
|---|---|
| przejęte hasło pracownika | drugi składnik, klucz dostępu dla właścicieli systemu, limit prób, alarm o nowym urządzeniu |
| klient, który zmienia numer w adresie i widzi cudze dane | prawo do rekordu w rdzeniu, losowe identyfikatory, testy izolacji |
| włamanie do innej strony na tym samym serwerze | osobna sieć, baza i sekrety; te same wymagania dla wszystkich aplikacji na serwerze (`20-wdrozenie-vps.md` §8) |
| zatruta biblioteka lub akcja CI | pliki blokady, przypięte commity, kwarantanna nowych wersji |
| wyciek sekretu przez publiczne repozytorium | blokada przy wypchnięciu, skan w CI, wymiana sekretu |
| zaszyfrowanie lub skasowanie danych | kopie u innego dostawcy, których serwer nie może usunąć, próba odtworzenia |
| zgubiony telefon lub laptop | krótka sesja, zdalne zakończenie sesji, szyfrowany dysk |
| pracownik z za dużym dostępem | najmniejsze prawa, zapis eksportów, lista przy odejściu |
| polecenie ukryte w mailu lub pliku | treść jest danymi, część czytająca nie ma narzędzi |

## 2. Co powstaje w którym kroku

| Krok | Zabezpieczenie | Test |
|---|---|---|
| przed 0.1 | dwuskładnikowe logowanie na GitHubie dla całej organizacji, skan sekretów z blokadą, CodeQL, prywatne zgłaszanie luk | `scripts/ustaw-repo.mjs`, lista w §6 |
| 0.1 | domyślna odmowa w API, nagłówki, CSP, ustawienia `prod` sprawdzane w CI, reguły `S` w ruff, kwarantanna 7 dni dla nowych bibliotek, zestaw `backend/tests/security/` | nagłówki i domyślna odmowa |
| 0.3 | Argon2id, hasła sprawdzane z listą wycieków, TOTP, klucz dostępu, zmiana identyfikatora sesji po logowaniu, ponowne potwierdzenie przy czynnościach wrażliwych | tabela uprawnień rola × punkt API |
| 0.4 | dziennik tylko do dopisywania, osobne konto bazy bez prawa `UPDATE` i `DELETE` na zdarzeniach | próba zmiany zapisu kontem aplikacji |
| 0.5 | klasy danych, pliki poza katalogiem publicznym, typ sprawdzany po treści | plik HTML udający zdjęcie |
| 0.6 | CSP z jednorazowym kodem, brak tokenów w pamięci przeglądarki | skrypt wstrzyknięty w nazwę klienta nie działa |
| 0.7 | token usługi trzymany jako skrót, osobny dla każdego komputera, wycofywany jednym ruchem | wycofany token |
| 0.15 | kontenery bez root i tylko do odczytu, skan obrazów, sekrety poza obrazem | test pliku stosu |
| 1.1 i dalej | trzy testy izolacji na każdy zasób: cudzy odczyt, cudza zmiana, cudze pole na liście | rejestr widoków: widok bez testów zatrzymuje CI |
| 1.16 | losowy token z terminem, limit prób, `noindex`, brak adresu z tokenem w `Referer` | zgadywanie i wygasły token |
| 1.20 | próba ataku (§5), procedura po włamaniu przećwiczona na sucho | raport odbioru |

## 3. Zasady dla kodu

- Punkt API bez zadeklarowanego prawa nie uruchamia się. Publiczne punkty są na jawnej liście w jednym pliku.
- Błąd przy sprawdzaniu prawa oznacza odmowę, nigdy zgodę.
- Dane wejściowe mają jawną listę pól. Nieznane pole daje błąd 400.
- Adres pobierany przez serwer pochodzi z listy dozwolonych hostów (ochrona przed SSRF).
- Podpisy, szyfrowanie i losowość tylko z biblioteki. Własnej kryptografii nie piszemy.
- Limity: logowanie, kody, publiczne linki, formularze, eksport, wysyłka plików.
- Czynności wrażliwe (eksport, zmiana dostępu, wyłączenie drugiego składnika, usunięcie danych osoby) wymagają ponownego potwierdzenia tożsamości i wysyłają powiadomienie do właścicieli systemu.
- Panelu administracyjnego Django nie wystawiamy na produkcji.

## 4. Zestaw testów „atakujący”

`backend/tests/security/` biegnie w każdym PR. Test nazywa się od nadużycia, np. `test_klient_a_nie_pobierze_oferty_klienta_b`. Rośnie z każdym krokiem. Usunięcie albo osłabienie takiego testu jest na liście „stop”.

## 5. Automatyczne sprawdzenia

| Co | Kiedy | Narzędzie |
|---|---|---|
| sekrety | przed wypchnięciem i w PR | blokada GitHuba, `make check-secrets` |
| workflow CI | PR | `make check-workflows` (zizmor) |
| kod | PR | ruff `S`, CodeQL |
| biblioteki | przy zmianie zależności i co noc | `make check-deps`, Dependabot |
| obrazy | po zbudowaniu (od 0.15) | skaner wybrany w kroku 0.15 |
| działająca aplikacja | przed odbiorem fali | OWASP ZAP na lokalnym stosie, tryb pasywny; aktywny tylko na lokalnym stosie, nigdy na serwerze |

**Przed przełączeniem repozytorium na prywatne:** CodeQL i skan sekretów GitHuba wymagają wtedy płatnego dodatku. Najpierw osobny PR dodaje do CI zamiennik analizy kodu (np. Semgrep), potem zmiana widoczności.

## 6. Co robi Krystian

Przed krokiem 0.1:

1. Organizacja na GitHubie: Settings → Authentication security → wymagaj dwuskładnikowego logowania. Najpierw sprawdź, że mają je wszyscy członkowie.
2. `node scripts/ustaw-repo.mjs --tak` i kontrola zakładki Security.
3. Szyfrowany dysk i blokada ekranu na komputerze, na którym pracuje Claude Code. Kopia `prywatne/` tylko w zaszyfrowanym miejscu.
4. Menedżer haseł dla dostępów. Kody zapasowe osobno od telefonu.

Przed prawdziwymi danymi: serwer według `20-wdrozenie-vps.md` §8 i wszystkie bramki z `09` §1.

Co kwartał: próba odtworzenia, przegląd kont i dostępów, wymiana sekretów, które wygasają.

## 7. Gdy coś się stanie

1. **Zatrzymaj:** wyłącz moduł albo system, zakończ wszystkie sesje, wymień sekrety.
2. **Zachowaj ślady:** kopia logów i bazy, zanim cokolwiek naprawisz.
3. **Oceń dane:** czyje i jakie. Naruszenie danych osobowych zgłasza się do UODO w ciągu 72 godzin od stwierdzenia, chyba że ryzyko dla osób jest mało prawdopodobne (RODO art. 33). Decyduje szef jako administrator danych, najlepiej z prawnikiem.
4. **Napraw** i dodaj test, który złapałby tę lukę.
5. **Zapisz** przebieg poza repozytorium.

Sekret, który trafił do repozytorium, jest spalony. Usunięcie go z historii nie wystarcza: trzeba go wymienić.
