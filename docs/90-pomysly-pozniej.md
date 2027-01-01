# 90. Pomysły na później

Wszystko, co nie należy do bieżącego kroku. Niczego nie kasujemy i niczego nie budujemy „przy okazji”. Pomysł wchodzi do planu decyzją Krystiana, najlepiej zamiast czegoś innego.

Jak dopisywać: data, kto (Krystian, szef, sesja), jedno zdanie o problemie, jedno o rozwiązaniu, przy której fali ma sens.

## Marketing i promocja (27.12.2026, Krystian)

Jedno miejsce w systemie na marketing firmy. System zna drogę od pierwszego kontaktu do zapłaconej faktury, więc może pokazać, skąd przychodzą klienci i która reklama zarabia.

| Część | Stan |
|---|---|
| źródło każdego zapytania, „kto polecił”, zgody na wiadomości | w planie, fala 1A |
| opinie: jedno pytanie po każdej zamkniętej sprawie | w planie, od fali 2; ta sama prośba do każdego klienta, bez nagrody |
| wiadomości do grup klientów ze zgodą | w planie, fala 4 |
| kalendarz publikacji i biblioteka materiałów | nowe |
| wynik kampanii obok zapytań i zysku | nowe |
| blog i treści odpowiadające na pytania klientów | nowe; treści powstają w panelu stron |

Zasady: promocja tylko za zgodą, najwyżej dwie wiadomości w miesiącu, żadnej do firmy z otwartą awarią. Do reklamy trafia konkretny wynik z systemu. Strefy pokazujemy klientom po pilotażu.

Materiały (rolki, zdjęcia, plakaty, teksty) i kampanie na Facebooku, Instagramie i TikToku to osobne opracowanie poza tym repozytorium.

## Strony firmy dostosowane do systemu (27.12.2026, Krystian)

Każda strona firmy ma być wejściem do systemu i Stref: formularze, źródło zapytania, oferta z linku, kod QR, logowanie do Stref, podstrona o Strefach, wynik obietnic, opinie, jedna lista usług. Podział na fale jest w `18-strefy.md` §5 i w tabeli epik w `14-plan-realizacji.md`. Zmiany na stronach powstają w repozytorium stron.

## Półka „Rozwój” (27.12.2026, Krystian)

W module Przydatne (fala 2): notatki z książek o sprzedaży i obsłudze, krótkie cytaty ze źródłem, linki do nagrań. Dla całego zespołu. Do systemu trafiają własne notatki i krótkie cytaty, nie kopie cudzych książek ani artykułów.

## Po przeglądzie ekranów (28.12.2026, Krystian)

| Pomysł | Po co | Przy której fali |
|---|---|---|
| porządek w danych przed importem z Subiekta: raport podwójnych i pustych kart | system od początku mówi prawdę | przed 1.2 |
| paszport obiektu: plan, zdjęcia, przewody, sprzęt | szybszy serwis po latach | 3, przy Zleceniach |
| SMS „jadę, będę 10:20” | klient nie dzwoni z pytaniem | 3 |
| trasa dnia: przeglądy kas po drodze | więcej wizyt na jednym wyjeździe | 3, przy Kasach |
| stan materiałów w aucie | bez powrotów po drobiazgi | 3 |
| przesunięcia towaru między sklepami | mniej zamówień tego, co jest | 5 |
| instalacja jako aplikacja z powiadomieniami w telefonie | szybsza reakcja | po odbiorze 1A |

## Odłożone po audycie (26.12.2026)

Nie rozpisujemy ich dalej, dopóki fale 1A i 2 nie działają: automatyczny odczyt Allegro, Przetargi, Faktury kosztowe, nowe firmy z CEIDG, trasa z zyskiem, wykrywacz wycieków, agent logujący się do paneli hurtowni, komunikator z grupami, program lojalnościowy i wysyłka w Strefie Klienta, czat AI dla klientów, prosta księgowość.

## Dodatki z wyłącznikiem

Spis u klienta, nadzór urządzeń (gotowy program, próba na dwóch lub trzech firmach), jeden abonament, rata przy ofercie, „Twój rok z PRO-KOM”, teczka powykonawcza. Opis: `prywatne/zrodla/raport-audytu.md` i `prywatne/zrodla/plan-calosci-v1.8.md`.

## Technika

| Pomysł | Kiedy wrócić |
|---|---|
| aplikacja na telefon (Expo) z pracą bez zasięgu i skanerem | próba po odbiorze 1A |
| kolejka scalania GitHuba | gdy konflikty po scaleniu zdarzają się częściej niż raz w tygodniu |
| tańszy runner dla joba `secrets` | po pierwszym miesiącu rozliczenia Actions |
| automatyczne porównanie zrzutów ekranów | gdy ekranów jest ponad 30 |
| pamięć podręczna paczek systemowych dla testów w przeglądarce (wzór ze stron) | gdy instalacja przeglądarki w CI trwa ponad 2 minuty |
| szukanie po znaczeniu po polsku | fala 3, po próbie na tekstach firmy |
| bramka MCP dla agentów, najpierw odczyt | po fali 3 |

## Dopisane przez sesje

| Pomysł | Kiedy wrócić |
|---|---|
| usuwanie położenia (EXIF) ze zdjęć przed pokazaniem ich klientowi | gdy pierwszy plik trafi do Strefy albo do oferty z linku |
| miniatury zdjęć | gdy lista zdjęć na telefonie ładuje się zauważalnie długo |
| dwa okna, dwie osoby na jednym komputerze: zapis bez przejścia do innego ekranu trafia na konto tej, która zalogowała się później (wiadomość między oknami albo identyfikator osoby sprawdzany przez API) | przed pierwszym zapisem pieniędzy, najpóźniej w kroku 1.17 |
| ekran komputerów z programem w firmie: lista, token, od kiedy nie ma danych (dziś tylko API) | przed instalacją programu w firmie, razem z krokiem instalatora (`docs/16`, S54) |
| przywracanie karty klienta z archiwum | gdy ktoś pierwszy raz zarchiwizuje kartę przez pomyłkę |
| ekran do układania zestawów (dziś tylko API) | razem z kreatorem ofert, krok 1.17 |
| zaplanowana stawka widoczna w cenniku przed dniem, od którego obowiązuje | gdy właściciel pierwszy raz ustali stawkę na później i zapyta, gdzie ona jest |
| poprawianie parametrów produktu na ekranie (dziś zostają takie, jak w pliku) | gdy ktoś poprosi o zmianę parametru, którego nie da się poprawić w pliku katalogu |
| wynik szukania w katalogu zostaje po powrocie z karty produktu (tekst w adresie) | gdy handlowcy zgłoszą, że wpisują drugi raz to samo |
| nowa stawka usługi ostrzega, gdy ktoś zmienił ją w tym samym czasie (`version` w API stawki) | gdy stawki zacznie ustalać więcej niż jedna osoba |
| limit czasu żądania w panelu, żeby okno dało się zamknąć przy zawieszonej sieci | kolejka Szybkiego zapisu już go ma (1.8); reszta panelu, gdy ktoś zgłosi zawieszone okno |
| suma kwot przy etapie na tablicy spraw (liczy serwer, nie ekran) | gdy sprawy mają wpisane wartości i ktoś o nią zapyta |
| wybór kolumn na liście spraw | gdy ktoś powie, której kolumny nie potrzebuje |
| historia sprawy na jej karcie: kto i kiedy zmienił etap, opiekuna albo dane (dziennik ją ma, brakuje adresu API) | razem z pytaniem S70 (b) |
| tekst w otwartym oknie Szybkiego zapisu przetrwa zamknięcie karty przez telefon, np. gdy aparat zabierze pamięć (dziś trzyma go tylko otwarta strona) | gdy ktoś zgłosi, że zapis zniknął przy robieniu zdjęcia |
| odpięcie klienta od sprawy przyciskiem (dziś można tylko zmienić na innego; API to umie) | gdy ktoś będzie tego potrzebował |
| autor zdjęcia przy wysyłaniu z kolejki (`author_id` w `POST /files`, jak przy tekście szkicu): dziś, gdy w trakcie wysyłania zaloguje się właściciel, zdjęcie zapisze się jako dodane przez niego | razem z następną zmianą w plikach (`core/files`) |
| usunięcie zapisanego widoku spraw bez wybierania go (dziś wybór zmienia filtry na ekranie) | gdy ktoś dojdzie do 12 widoków |
| powód odrzucenia propozycji AI (jedno pole do wyboru), żeby było widać, co model czyta źle | razem z pierwszym ekranem propozycji |
| polecenie, które uruchamia zestaw 20 maili na prawdziwym modelu i pokazuje trafienia (dziś `quality_of` z powłoki Django) | razem z adapterem pierwszego dostawcy |
| przyjęcie propozycji od razu z opiekunem i następnym krokiem, bez osobnego „Biorę” | razem z pierwszym ekranem propozycji |
