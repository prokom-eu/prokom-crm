# 20. Wdrożenie na VPS firmy

Decyzja: ADR 0010. Adresu serwera, kont i dostępów nie zapisujemy w repozytorium: są w menedżerze haseł.

## 1. Kolejność

| Etap | Kiedy | Dane | Co musi działać |
|---|---|---|---|
| Komputer Krystiana | od kroku 0.1 | zmyślone | `make dev` |
| Staging na VPS | po kroku 0.6 (krok 0.15) | tylko zmyślone | obrazy, logowanie z drugim składnikiem, wejście za dodatkowym hasłem, `noindex` |
| Test zespołu na stagingu | po kroku 1.10 | tylko zmyślone | klienci, sprawy, szybki zapis, ekran Dziś |
| Produkcja na VPS | po odbiorze 1A (1.20) | prawdziwe | wszystkie bramki z `09-bezpieczenstwo-rodo.md` §1 |

## 2. Zanim cokolwiek trafi na serwer: pomiar

Uruchamia Krystian na serwerze, w dzień roboczy w godzinach pracy:

```bash
free -h
df -h /
docker stats --no-stream
docker system df
```

Zielone światło dla stagingu: co najmniej 3 GB dostępnej pamięci i dysk poniżej 60%. Dla produkcji razem ze stagingiem: co najmniej 5 GB i dysk poniżej 60%. Przy mniejszym zapasie najpierw porządki (`docker image prune`), potem decyzja o większym pakiecie.

## 3. Stos i limity pamięci

Wartości startowe są szacunkiem. Koryguje je pomiar po tygodniu pracy.

| Kontener | Produkcja | Staging |
|---|---|---|
| wejście (`gateway`, jedyny w sieci wspólnego Nginx) | 64 MB | 64 MB |
| API (Django) | 768 MB | 512 MB |
| panel i Strefa (Next.js) | 512 MB | 384 MB |
| zadania w tle (Celery) | 512 MB | 256 MB |
| harmonogram (Celery beat) | 192 MB | 128 MB |
| PostgreSQL | 1024 MB | 384 MB |
| Redis | 128 MB | 96 MB |
| **Razem** | **ok. 3,1 GB** | **ok. 1,8 GB** |

Zasady: osobna sieć i wolumeny na stos, kontenery bez uprawnień root, limit wielkości logów, liczba procesów API ustawiona wprost (nie z liczby rdzeni), nagłówki `X-Forwarded-Proto` i `X-Real-IP` nadpisywane przez wspólny Nginx (`proxy_set_header X-Real-IP $remote_addr;`) i przekazywane dalej bez zmiany.

## 4. Jak powstaje i wchodzi wersja

1. Scalenie do `main` buduje obrazy w GitHub Actions i zapisuje je w prywatnym rejestrze pod numerem commita.
2. Krystian uruchamia na serwerze `deploy.sh staging <commit>`.
3. Skrypt pobiera obrazy, robi kopię bazy (produkcja: zawsze), wykonuje migracje, sprawdza konto bazy (`manage.py check_database_account`), uruchamia kontenery i sprawdza `health`.
   Migracje biegną z `DATABASE_URL` właściciela tabel, kontenery z `DATABASE_URL` konta aplikacji (`prokom_app`). Baza ma od początku dwa konta z różnymi hasłami, a hasła właściciela nie zna żaden stale działający kontener. Właściciel tabel nie jest superużytkownikiem, ale jest właścicielem bazy.
4. Produkcja: ten sam commit, który przeszedł staging, poleceniem `deploy.sh prod <commit>`.
5. Cofnięcie: `deploy.sh prod <poprzedni commit>`. Dlatego migracje są wstecznie zgodne (`.claude/rules/migrations.md`).

Wpis hosta we wspólnym Nginx to mały PR w repozytorium stron.

## 5. Adresy

Rekomendacja: `system.pro-kom.eu` dla zespołu, `klient.pro-kom.eu` dla obu Stref (tak jak w dokumencie z października), `staging-system.pro-kom.eu` dla testów. Ostateczny wybór: K12. Dodanie subdomen nie zmienia rekordów poczty firmy.

## 6. Kopie

- codziennie baza i pliki, zaszyfrowane, poza serwerem, u innego dostawcy,
- alarm, gdy kopii nie ma od 26 godzin,
- próba odtworzenia do pustej bazy przed pierwszymi prawdziwymi danymi i potem raz na kwartał.

Mechanizm można wziąć ze stosów, które już działają na serwerze.

## 7. Podział pracy

| Kto | Co |
|---|---|
| Claude Code | obrazy, pliki stosu, skrypt wdrożenia, workflow budowania, instrukcja, testy lokalne tego wszystkiego |
| Krystian | pomiar, sekrety na serwerze, DNS, uruchomienie skryptu, próba odtworzenia |

Klucz do serwera nie trafia do sesji Claude Code ani do GitHub Actions na tym etapie.

## 8. Zabezpieczenie serwera przed prawdziwymi danymi

Wykonuje Krystian. Claude Code przygotowuje instrukcję, ale nie łączy się z serwerem.

1. SSH tylko kluczem, bez logowania hasłem i bez konta root. Panel dostawcy z drugim składnikiem.
2. Zapora: z internetu dostępne tylko 80 i 443, a SSH z ograniczonych adresów albo przez VPN. Sprawdzić z zewnątrz, bo Docker potrafi ominąć regułę zapory.
3. Automatyczne poprawki bezpieczeństwa systemu i termin na restart.
4. Kontener wejściowy to jedyny punkt styku. Żaden kontener nie ma gniazda Dockera ani trybu uprzywilejowanego.
5. Sekrety czytelne tylko dla konta wdrożenia, inne dla stagingu i produkcji.
6. Kopie szyfrowane kluczem, którego nie ma na serwerze. Konto do kopii może dopisywać, nie może kasować.
7. Logi logowań i alarmy poza serwerem: seria błędnych prób, nowe konto, duży eksport, brak kopii.
8. Pozostałe aplikacje na tym serwerze mają te same poprawki. Najsłabsza strona wyznacza poziom bezpieczeństwa całości.

Produkcja zostaje na tym serwerze (ADR 0010). Dlatego dochodzą trzy wymagania:

9. Stos CRM ma osobne konto systemowe do wdrożeń i katalog, którego nie czyta żadne inne konto poza rootem.
10. Kontenery wszystkich aplikacji, także stron, działają bez root, bez trybu uprzywilejowanego i bez gniazda Dockera. To zamyka najkrótszą drogę z zaatakowanej strony na serwer.
11. Kontrola całego serwera (punkty 1–10) przed prawdziwymi danymi, a potem co kwartał i po każdej nowej aplikacji. Wynik zostaje poza repozytorium. Otwarta uwaga krytyczna albo wysoka w dowolnej aplikacji na serwerze wstrzymuje start produkcji CRM.
