# 18. Strefa Biznes i Strefa Klienta

Strefa to okno na te same dane, a nie osobny system. Klient zgłasza, zespół działa, klient widzi postęp. Strefa Biznes jest dla firm, Strefa Klienta dla osób prywatnych. Pełna koncepcja: `prywatne/zrodla/strefa-biznes-koncepcja.md`. Ekrany: plansze `Strefa`, `Telefon`, `SB-*`, `SK-*`, `P-Oferta`, `P-QR` i `CentrumStrefy` w `prywatne/ekrany/premium/` (mapa w `17-wyglad.md` §7).

Strefa startuje po tym, jak zespół pracuje w systemie: klient widzi tylko to, co zespół ma w danych. Dlatego w falach 0 i 1A powstają fundamenty, a nie ekrany Stref.

## 1. Co powstaje w której fali

| Element | Co musi umieć system | Fala |
|---|---|---|
| Zgody na wiadomości | zgoda osobno dla każdego kanału, z datą | 1A (krok 1.1) |
| Kto polecił | powiązanie nowego klienta z polecającym | 1A (krok 1.1) |
| Podgląd oferty z linku | losowy token z terminem, publiczny serializer, kod QR | 1A (krok 1.16) |
| Wejście `(strefa)` w aplikacji | osobne drzewo ekranów z własnym układem głównym, zakaz importu panelu, pusta strona `/strefa` | fala 0 (krok 0.6) |
| Dziennik zdarzeń Strefy | kto i kiedy otworzył, zapytał, zaakceptował | 1B |
| Oferta z linku z „Akceptuję”, pytaniem i dodatkami | zmiana etapu, proforma z kodem QR | 2 |
| Automatyczne potwierdzenie zgłoszenia | numer sprawy, opiekun, termin odpowiedzi | 2 |
| Stałe warunki i numer klienta, limit kupiecki | warunki handlowe z kontrolą minimalnego zysku | 2 |
| Pilotaż Strefy Biznes | konto firmy, Opisz swoimi słowami, oferty, zgłoszenia, sprzęt, dokumenty, śledzenie wizyty, pasek wiadomości | 3 |
| Kod QR na urządzeniu | zgłoszenie bez konta, bez danych firmy | 3 |
| Strefa widziana z systemu | aktywność klienta, osoby z dostępem, podgląd tylko do oglądania | 3 podstawa, 4 całość |
| Strefa Biznes dla wszystkich | zamawianie i wysyłka, pracownicy i role, promocje, polecenia, Centrum Strefy | 4 |
| Strefa Klienta | zapytania, rezerwacje, status naprawy, dowody zakupu, kody | 5 |
| Czat AI | rozmowa kończy się sprawą, człowiek zawsze dostępny | po czacie firmowym |

## 2. Zasady, które obowiązują już teraz

Reguły dla plików: `.claude/rules/public-api.md`. Najważniejsze:

- Klient nigdy nie widzi ceny zakupu, zysku, marży, hurtowni, notatek wewnętrznych ani haseł. Pilnuje tego test przy każdym publicznym wyjściu.
- Konta klientów to osobny model, osobna sesja i osobne API. Błąd w Strefie nie otwiera panelu firmy.
- Każda wiadomość ze Strefy wpada do tej samej sprawy co mail.
- Najpierw link, potem konto. Oferta i status działają z bezpiecznego linku. Konto zakłada ten, komu się przyda.
- Konto firmy: NIP, dane z GUS, potwierdzenie e-mailem. Historię, sprzęt i dokumenty firma widzi dopiero po zatwierdzeniu konta przez opiekuna, bo NIP jest publiczny.
- Kod QR na urządzeniu bez konta pozwala tylko wysłać zgłoszenie. Nie pokazuje żadnych danych firmy.
- Uczciwe słowa: „działa” tylko o sprzęcie, który nadzorujemy; pokazujemy tylko potwierdzoną cenę i termin; gdy termin się przesuwa, piszemy pierwsi.
- Podgląd ekranu klienta przez pracownika służy tylko do oglądania i zostawia zdarzenie. Nikt nie akceptuje niczego za klienta.
- Strefy nie reklamujemy klientom przed pilotażem.

## 3. Opisz swoimi słowami

Najważniejsza funkcja obu Stref. Klient pisze, nagrywa albo robi zdjęcie i nie wybiera kategorii.

1. Najpierw działa bez AI: słowa kluczowe i lista urządzeń klienta.
2. Potem AI rozpoznaje sprawę, a opiekun widzi propozycję (`Proposal`).
3. Przydział dzieje się sam dopiero wtedy, gdy przez miesiąc co najmniej 9 na 10 propozycji nie wymaga poprawki.
4. Złość, reklamacja albo zagrożenie: od razu człowiek, bez dopytywania.
5. Gdy AI nie działa, wiadomość wpada zwykłą drogą i klient nie widzi błędu.

To ten sam mechanizm co Szybki zapis po stronie zespołu: szkic, rozpoznanie, propozycja, decyzja człowieka. Budując `capture` w fali 1A, nie zamykaj go na jednego autora: sprawcą szkicu może być później klient.

## 4. Obietnica i polecenia

Mechanizmy z wyłącznikiem i ustawieniami. Włącza je właściciel firmy.

| Mechanizm | Co musi umieć system | Fala |
|---|---|---|
| Pomiar obietnic | godzina zgłoszenia, obiecany czas, pierwsza odpowiedź | zapis od 1A, raport w 2 |
| Obietnica działa sama | po spóźnieniu dopisuje darmowy dojazd i powiadamia właściciela; limit miesięczny | 3, po 3 miesiącach pomiaru |
| Link polecający i podziękowanie | nalicza po zapłaconej fakturze, tylko z zysku, bez instytucji publicznych | 3, pilotaż |
| Wynik obietnic na stronach | ta sama liczba co w systemie | 4 |

## 5. Strony firmy i Strefy

Strony firmy stają się wejściem do systemu i Stref. Zmiany powstają w repozytorium stron; tutaj powstaje strona przyjmująca.

| Zmiana na stronach | Co powstaje w tym repozytorium | Fala |
|---|---|---|
| formularze wysyłają zapytanie do systemu | punkt API dla formularzy, sprawa z opiekunem i potwierdzeniem | 2 |
| źródło zapytania przy sprawie | pola źródła: strona, podstrona, kampania | 2 (pole źródła od 1A) |
| oferta z linku w barwach linii | publiczna strona oferty | 1A podgląd, 2 akceptacja |
| kod QR na sprzęcie | strona zgłoszenia bez konta | 3 |
| przycisk i podstrona o Strefach | logowanie do Stref | po pilotażu |
| wynik obietnic, opinie | publiczne, zagregowane dane | 4 |
| jedna lista usług | usługi jako dane z jednego miejsca | 3 |

## 6. Przed budową Strefy (fala 3)

- Plansze Stref mają nowy wygląd (28.12.2026). Przed falą 3 sprawdzić je z dwiema firmami z pilotażu.
- Lista 5–10 firm do pilotażu. Przed zaproszeniem opiekun uzupełnia sprzęt, terminy i dokumenty: puste konto zniechęca od razu.
- Regulamin, informacja o przetwarzaniu danych i pełny test bezpieczeństwa przed otwarciem dla wszystkich.
- Decyzja, czy firmy widzą w Strefie swoje niezapłacone faktury.

## 7. Konta klientów: jak powstają i jak się wchodzi

Plansze: `NowyKlient`, `L-Zaproszenie`, `L-Rejestracja`, `L-Logowanie`, `L-Haslo`, `L-Wygasl`, `SB-Nowe`, `T-Zaproszenie`, `T-Logowanie`. Decyzja: ADR 0014.

| Droga | Przebieg | Fala |
|---|---|---|
| zaproszenie (główna) | pracownik zakłada kartę i wskazuje osobę → link SMS-em, mailem albo kod QR przy ladzie → klient ustawia klucz dostępu albo hasło → od razu widzi swoje dane | 3 |
| rejestracja firmy | NIP → dane z GUS → osoba, e-mail, hasło → potwierdzenie adresu → można pisać → opiekun potwierdza firmę → historia, sprzęt i dokumenty | 4 |
| rejestracja osoby prywatnej | imię, e-mail, telefon → kod SMS → dopiero wtedy dołączamy wcześniejsze zakupy | 5 |

Stany konta firmy: `invited` → `active`; `email_unconfirmed` → `awaiting_approval` → `active`; z każdego do `disabled`. Konto w stanie `awaiting_approval` ma prawo tylko do wysłania i czytania własnych zgłoszeń.

Zasady:

- Pracownik nigdy nie ustawia ani nie widzi hasła klienta.
- Link zaproszenia: 7 dni, jednorazowy, w bazie skrót; nowy unieważnia stary. Link do logowania i zmiany hasła: 15 minut. Zużywa je przycisk na stronie, a nie samo otwarcie.
- Logowanie, link i reset odpowiadają tak samo dla adresu, którego nie ma. Limity prób jak u pracowników.
- Hasło od 12 znaków, bez wymogu znaków specjalnych, sprawdzane z listą wycieków. Klucz dostępu jako pierwszy wybór w telefonie. Administrator firmy ma drugi składnik.
- Regulamin i informacja o danych: osobna zgoda od zgody na promocje. Promocje są dobrowolne i domyślnie wyłączone.
- Zmiana hasła kończy inne sesje. Zaproszenie osoby z firmy klienta wysyła jej administrator.
