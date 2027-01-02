# 24. Sklep stacjonarny

Dział dla osoby za ladą. Jedna osoba sprzedaje, przyjmuje naprawy, wprowadza faktury i zamawia towar, więc każdy ekran zakłada, że ktoś jej zaraz przerwie: najważniejsza rzecz jest na górze, a sprawę zapisuje się jednym zdaniem. Kroki: fala 5S w `14-plan-realizacji.md`. Ekrany: `prywatne/ekrany/premium/zrzuty/Sklep`, `SS-*`, `T-SS-*`. Decyzja: ADR 0020.

Rozwija „Dzień sklepu” z epiki fali 5. „Odbiory”, „Promocje i kody” i podgląd napraw zostają w swoich miejscach.

## 1. Zasady

1. Stany, dokumenty i paragony są w Subiekcie GT. System je **czyta** przez program w firmie. Przyjęcie towaru i poprawkę stanu zatwierdza człowiek w Subiekcie, dopóki próba Sfery nie pozwoli na więcej.
2. System niczego sam nie zamawia. Przygotowuje listę z powodem przy każdej pozycji.
3. Ceny liczy serwer, nigdy AI. Poniżej minimalnej ceny decyduje szef.
4. Zakup, zysk i hurtownia znikają po „Obróć ekran do klienta” i nigdy nie trafiają na cenówkę. Znikają z drzewa strony, nie tylko z widoku.
5. Przy obniżce cenówka pokazuje najniższą cenę z 30 dni przed obniżką.
6. Porównujemy sklepy i towar, nigdy pracowników.
7. Godziny ruchu liczymy z paragonów, przyjętych napraw i zapisanych pytań. Licznika wejść nie ma i nie udajemy, że jest.
8. Do klienta nic nie wychodzi bez kliknięcia pracownika.

## 2. „Pod ręką”

Pasek na dole każdego ekranu działu: „Klient przy ladzie”, notatka jednym zdaniem, otwarte zadania, skaner.

„zadzwonić do pani Haliny jutro o 10, 600 100 200” → **Oddzwoń**, jutro 10:00, pani Halina, numer. Człowiek widzi wynik przed zapisem i może go poprawić.

- Rodzaje: oddzwoń, zapytaj, zamów, odłóż, cena, zadanie.
- Rozpoznawanie to reguły w domenie (dni, godziny, telefon, czasownik), bez AI. Zestaw co najmniej 60 zdań z oczekiwanym wynikiem jest testem.
- Pod spodem to ten sam Szybki zapis i te same zadania co w całym systemie (`06`), a nie osobna lista.
- Dyktowanie głosem: osobna decyzja (koszt, dane). Na start klawiatura telefonu ma własne dyktowanie.

## 3. Ekrany

| Ekran | Plansza | Co daje | Skąd dane | Krok |
|---|---|---|---|---|
| Dzień sklepu | `Sklep` | jedna najważniejsza sprawa, oś dnia, zadania, braki, odbiory, dostawa, wiadomość z wczoraj | zadania; od 5S.3 Subiekt | 5S.2 |
| Przy ladzie | `SS-Lada` | skan lub nazwa: cena, miejsce, stan, do ilu można zejść, co gdy nie ma, co dołożyć | Subiekt | 5S.3 |
| Zadania i notatki | `SS-Zadania` | na godzinę, na wolną chwilę, na później, czeka na innych, powtarzalne | zadania | 5S.1 |
| Towar na stanie | `SS-Towar` | co skończy się najszybciej, na ile dni wystarczy | Subiekt | 5S.4 |
| Zatowarowanie | `SS-Braki` | lista według hurtowni, powód, próg darmowej dostawy, czego nie zamawiać | Subiekt, hurtownie | 5S.5 |
| Ceny i cenówki | `SS-Cenowki` | zmiany z nocy, podgląd etykiety, arkusz do druku, różnice półka–kasa | Subiekt | 5S.6 |
| Przyjęcie dostawy | `SS-Dostawa` | skanowanie, różnice, kto czeka na towar, cenówki po przyjęciu | dokument z hurtowni | 5S.7 |
| Kasa i koniec dnia | `SS-Zmiana` | lista otwarcia i zamknięcia, liczenie gotówki, wiadomość na jutro | człowiek, Subiekt | 5S.8 |
| Co zalega | `SS-Zalega` | zamrożone pieniądze, przecena z zyskiem na żywo, przesunięcie, zestaw | historia sprzedaży | 5S.9 |
| Wyniki sklepu | `SS-Wyniki` | trzy wnioski z przyciskami, godziny ruchu, na czym zarabiamy, co kupują razem | historia sprzedaży | 5S.9 |
| Liczenie towaru | `SS-Liczenie` | dziesięć rzeczy dziennie, powód różnicy | Subiekt | 5S.10 |
| Plan sklepu | `SS-Plan` | rzut z półkami: zysk, braki, zalega | oznaczenia półek | 5S.10 |

Telefon: `T-SS-Start`, `T-SS-Lada`, `T-SS-Notatka`, `T-SS-Braki`, `T-SS-Dostawa`, `T-SS-Cenowka`. Tryb ciemny: `Noc-Sklep`, `Noc-SS-Lada`.

## 4. Reguły

**Na ile dni wystarczy.** `stan ÷ średnia sprzedaż dzienna z 60 dni`, z pominięciem dni bez towaru. Mniej niż 5 sprzedanych sztuk w okresie: „za mało danych”, bez liczby.

**Propozycja zamówienia.** `potrzeba do następnej dostawy + zapas − stan − w drodze`, zaokrąglona do opakowania. Każda pozycja ma powód: „kończy się za 3 dni”, „klient czeka”, „pytali 4 razy”. Pozycja do progu darmowej dostawy jest wyraźnie opcjonalna.

**Do ilu można zejść.** Cena minimalna z reguły działu. Sprzedawca widzi kwotę, nie widzi zakupu, jeśli nie ma do niego prawa.

**Zalega.** Brak sprzedaży przez 90 dni (ustawienie) i stan powyżej zera. Przecena pokazuje zysk po zmianie i najniższą cenę z 30 dni.

**Kasa.** Różnica powyżej progu wymaga powodu. System porównuje z raportem z Subiekta, niczego nie księguje.

## 5. Dane

| Obiekt | Najważniejsze pola |
|---|---|
| `StorePoint` | nazwa punktu, magazyn w Subiekcie, godziny |
| `StockLevel` | produkt, punkt, stan, kiedy odczytany |
| `SalesDay` | produkt, punkt, dzień, sztuki, wartość netto, zysk (poufne) |
| `ShelfPlace` | punkt, oznaczenie, położenie na planie, produkty |
| `ReplenishmentList`, `ReplenishmentLine` | hurtownia, pozycje, powód, decyzja |
| `DeliveryCheck`, `DeliveryDifference` | dokument, zeskanowane, różnice |
| `PriceTagJob` | produkty, rozmiar, kto wydrukował |
| `CashClosing` | punkt, dzień, policzone, według raportu, powód różnicy |
| `CountTask` | produkty na dziś, policzone, powód |
| `ShiftNote` | wiadomość na jutro |

Uprawnienia: `store.view`, `store.price.view_minimum`, `store.cost.view`, `store.order_list.approve`, `store.delivery.check`, `store.price_tag.print`, `store.cash.close`, `store.results.view`.

## 6. Do ustalenia

| Nr | Sprawa | Rekomendacja | Przed krokiem |
|---|---|---|---|
| T1 | Zakopane: sklep z towarem czy sam serwis | jeśli serwis, kolumna Zakopane znika przełącznikiem | 5S.3 |
| T2 | Rabka i Zakopane jako osobne magazyny w Subiekcie, stany minimalne | sprawdzić w próbie 0.8 | 5S.3 |
| T3 | oznaczenia półek (A1, B2) | nakleić przed 5S.10, bez nich nie ma planu ani miejsca | 5S.10 |
| T4 | drukarka: A4 czy etykiety; skaner czy telefon | na start A4 i telefon | 5S.6 |
| T5 | od jakiej ceny sprzedawca pyta szefa | ustawienie działu | 5S.3 |
| T6 | prawdziwe progi darmowej dostawy i godziny zamówień | lista w ustawieniach hurtowni | 5S.5 |
| T7 | podział z aplikacją PRO-KOM Oferty (smartfony, TV) | telefony zostają tam, tu tylko odnośnik | 5S.5 |
