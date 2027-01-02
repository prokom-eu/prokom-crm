# Dokumentacja PRO-KOM System: indeks

Ta dokumentacja jest źródłem prawdy dla kodu. Kolejność pierwszeństwa przy sprzeczności:

1. `docs/NN-*.md` (specyfikacja),
2. `docs/adr/` (decyzje),
3. `prywatne/zrodla/` (koncepcja z rozmów z grudnia 2026: plan v1.8, moduły, Strefa, audyt, analiza rynku).

Rozjazd między nimi zapisz w `16-otwarte-kwestie.md`. Nie rozstrzygaj go po cichu w kodzie.

## Jak czytać

- Zaczynasz pracę w repozytorium: `CLAUDE.md`, potem `14-plan-realizacji.md` i `15-praca-autonomiczna.md`.
- Robisz krok: dokument dziedzinowy wskazany w kroku, `12-standardy-kodu.md`, właściwe reguły z `.claude/rules/`.
- Krystian przed pierwszą sesją: `START-TUTAJ.md` w korzeniu repozytorium.

## Dokumenty

| Plik | Co zawiera | Stan |
|---|---|---|
| `01-wizja-i-zakres.md` | po co jest system, dla kogo, granice, fale, czego nie budujemy | gotowy |
| `02-slownik.md` | pojęcia firmy i ich nazwy w kodzie | gotowy, rośnie z każdym klockiem |
| `03-architektura.md` | układ repozytorium, warstwy, rdzeń i klocki, API, procesy | gotowy |
| `04-model-danych.md` | obiekty, pola, powiązania, identyfikatory, historia | gotowy dla fal 0 i 1A |
| `05-rdzen.md` | konta, uprawnienia, zdarzenia, czynności, klasy danych, moduły, czas, pieniądze | gotowy |
| `06-klienci-sprawy.md` | Klienci, Sprawy, Zadania i Słowo, Szybki zapis, ekran Dziś | gotowy dla fali 1A |
| `07-oferty.md` | Katalog, Cennik usług, Oferty, zgody, PDF, Szybka oferta | gotowy dla fali 1A |
| `08-integracje.md` | program w firmie, Subiekt, SeKaFi, GUS, KSeF, pliki hurtowni, poczta, Sfera | gotowy; szczegóły po próbach |
| `09-bezpieczenstwo-rodo.md` | wymagania bezpieczeństwa i danych osobowych | gotowy; lista „stop” |
| `10-ai-fundament.md` | dziesięć elementów fundamentu AI, bramka, testy, kolejność | gotowy |
| `11-strategia-testow.md` | piramida testów, budżet czasu, co biegnie gdzie, ścieżki e2e | gotowy |
| `12-standardy-kodu.md` | zasady kodu, definicja „gotowe”, checklista przeglądu | gotowy |
| `13-ci-cd-i-pr.md` | CI, wymagane sprawdzenia, scalanie, czerwony main, plan GitHuba | gotowy |
| `14-plan-realizacji.md` | kroki fal 0, 1A, 1E i 5S z kryteriami akceptacji, dalsze fale jako epiki | gotowy; statusy aktualizuje każdy krok |
| `15-praca-autonomiczna.md` | co Claude Code robi sam, co czeka na Krystiana, czego nie robi nigdy | gotowy; lista „stop” |
| `16-otwarte-kwestie.md` | pytania i decyzje, które czekają | żywy |
| `17-wyglad.md` | wygląd, tokeny, osobiste ustawienia, powłoki, stanowiska, mapa 177 plansz, kiedy ekran jest gotowy | gotowy |
| `18-strefy.md` | Strefa Biznes i Strefa Klienta: zasady i co powstaje w której fali | gotowy; szczegóły przed falą 3 |
| `19-katalog-funkcji.md` | 42 funkcje w siedmiu obszarach, Strefy, ekrany publiczne: fala, ekran, klocek, sprawdzian „gotowe, gdy” | gotowy; rośnie z rozpisaniem fal |
| `20-wdrozenie-vps.md` | staging i produkcja na VPS firmy: kolejność, pomiar, limity, kopie, podział pracy | gotowy; liczby po pomiarze |
| `21-bezpieczenstwo-od-startu.md` | zagrożenia, zabezpieczenia krok po kroku, testy „atakujący”, automatyczne sprawdzenia, procedura po włamaniu | gotowy |
| `22-pasek.md` | pasek u góry: szukanie, pytania i polecenia jednym zdaniem | gotowy |
| `23-e-sklep.md` | zarządzanie sklepem internetowym: zamówienia, wiadomość do handlowca, zysk, ceny, zwroty, automaty | propozycja; kroki w fali 1E |
| `24-sklep-stacjonarny.md` | dział dla osoby za ladą: dzień sklepu, braki, cenówki, dostawy, wyniki | propozycja; kroki w fali 5S |
| `25-kontrakt-sklep.md` | wiadomości między systemem a stroną sklepu (`prokom-sklep`); przykłady w `shared/crm-contract/` | propozycja; zmiana to lista „stop” |
| `90-pomysly-pozniej.md` | pomysły poza bieżącym zakresem | żywy |

## Decyzje (ADR)

Decyzje Krystiana z 26–27.12.2026. Zmienia je tylko nowy ADR albo decyzja Krystiana zapisana w tym samym pliku.

| Nr | Decyzja | Status |
|---|---|---|
| 0001 | Modularny monolit Django i jedna aplikacja Next.js | obowiązuje |
| 0002 | Czynność: uprawnienie, idempotencja i zdarzenie w jednej transakcji | obowiązuje |
| 0003 | Pieniądze liczy tylko serwer | obowiązuje |
| 0004 | Kontrakt API w repozytorium, typy generowane i niecommitowane | obowiązuje |
| 0005 | Testy w przeglądarce poza PR, budżet czasu sprawdzeń | obowiązuje |
| 0006 | Scalanie bez „aktualnej gałęzi”, pełne sprawdzenie na main, liniowe migracje | obowiązuje |
| 0007 | Autonomia Claude Code z listą „stop” egzekwowaną skryptem | obowiązuje |
| 0008 | Kod po angielsku, interfejs i dokumentacja po polsku | obowiązuje |
| 0009 | Identyfikatory UUID i czytelne numery nadawane przez bazę | obowiązuje |
| 0010 | System stoi na obecnym VPS firmy, w osobnych stosach | obowiązuje |
| 0011 | Repozytorium na początku publiczne, dokumenty wewnętrzne w lokalnym katalogu `prywatne/` | obowiązuje do przełączenia |
| 0012 | Bezpieczeństwo według OWASP ASVS 5.0 poziom 2, od kroku 0.1 | obowiązuje |
| 0013 | Spokojny wygląd z osobistymi ustawieniami zamiast kreski ze szczytami | obowiązuje |
| 0014 | Konto klienta z zaproszenia, hasło ustawia tylko klient | obowiązuje |
| 0015 | Pasek u góry na regułach, bez AI | obowiązuje |
| 0016 | Oferta z biura przez właściciela, lada od razu, wysłanie bez szefa z powodem | obowiązuje |
| 0017 | Panel napraw zostaje źródłem napraw, CRM pracuje przez jego API | propozycja |
| 0018 | PDF oferty robi WeasyPrint z HTML | propozycja |
| 0019 | E-sklep to klocek w tym systemie, strona sklepu to osobna aplikacja | propozycja |
| 0020 | Sklep stacjonarny czyta Subiekta, dokumenty wystawia człowiek | propozycja |

## Ekrany

`prywatne/ekrany/` zawiera klikalny projekt ekranów: 177 plansz obowiązującego wyglądu (`premium/`), w tym 48 plansz działów E-sklep i Sklep stacjonarny. Pozostałe podkatalogi to wcześniejszy wygląd: tylko do wglądu, nie wzór. Dane na ekranach są zmyślone, ale spójne. Opis katalogu: `prywatne/ekrany/README.md`. Mapa plansza → krok: `17-wyglad.md` §7.

## Pozostałe katalogi

| Katalog | Co zawiera |
|---|---|
| `docs/spikes/` | raporty z prób technicznych (skill `/spike`) |
| `docs/odbiory/` | dzienniki i raporty odbioru fal (skille `/fala`, `/odbior`) |
| `prywatne/opracowania/` | tylko lokalnie: opracowania kroków, etapów i fal w PDF (skill `/opracowanie`) |
| `prompty/` | gotowe polecenia startowe dla sesji Claude Code |
| `shared/crm-contract/` | kontrakt ze stroną sklepu; ten sam katalog co w repozytorium `prokom-sklep` |
| `shared/test-vectors/` | wspólne przypadki testowe pieniędzy i dni roboczych |
| `infra/github/` | reguła gałęzi main i lista „stop” |
| `infra/claude/` | ustawienia trybu auto do wczytania przez Krystiana |
