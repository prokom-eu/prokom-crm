# ADR 0014: Konto klienta powstaje z zaproszenia, a hasło ustawia tylko klient

**Status:** obowiązuje · **Data:** 2026-12-28 · **Decyzja:** Krystian Potaczek

## Kontekst

Klient może założyć konto sam, dostać je od nas z hasłem albo dostać link. NIP jest publiczny, więc sama rejestracja nie dowodzi, że to ta firma. Hasło wysłane mailem zostaje w skrzynce i często nie jest zmieniane.

## Decyzja

Główna droga to zaproszenie: pracownik zakłada kartę i dostęp, a klient z linku ustawia klucz dostępu albo hasło. Rejestracja samodzielna istnieje, ale historię, sprzęt i dokumenty odsłania dopiero opiekun. Hasła nadanego przez pracownika system nie ma w ogóle.

## Konsekwencje

- Link zaproszenia: losowy token, w bazie tylko skrót, ważny 7 dni, jednorazowy. Nowy link unieważnia stary.
- Link do logowania: 15 minut, jednorazowy. Odpowiedź jest taka sama dla adresu, którego nie ma.
- Otwarcie linku niczego nie zużywa: skanery poczty otwierają linki same. Zużywa go dopiero przycisk.
- Zaproszenie wysyła osoba z prawem do klienta; zdarzenie zapisuje kto, komu i jakim kanałem.

## Alternatywy odrzucone

- Hasło tymczasowe do zmiany przy pierwszym wejściu: krąży w mailach i SMS-ach.
- Tylko rejestracja: większość stałych klientów nigdy by jej nie zaczęła.
- Tylko link bez konta: nie da się oddzielić osób w jednej firmie.

## Jak sprawdzimy, że decyzja była dobra

Pilotaż: co najmniej 8 na 10 zaproszonych firm wchodzi do Strefy bez telefonu z prośbą o pomoc.
