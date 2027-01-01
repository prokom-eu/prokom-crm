# ADR 0018: PDF oferty robi WeasyPrint z HTML

**Status:** propozycja, czeka na Krystiana (nowa zależność) · **Data:** 2027-01-01

## Kontekst

Klient dostaje ofertę jako PDF: w mailu, z lady i z linku. Układ zmienia się z blokami i wariantami, a tabela bywa na kilka stron. Chcemy jednego opisu wyglądu, prawdziwego tekstu w pliku (da się zaznaczyć, przeszukać i przeczytać czytnikiem) i polskich znaków.

## Decyzja

1. PDF powstaje z szablonu HTML i CSS przez WeasyPrint. Reszta systemu zna tylko port `PdfRenderer`: HTML na wejściu, plik na wyjściu.
2. Silnik nie otwiera żadnego adresu ani pliku poza krojem Geist, który leży obok adaptera. Tekst wpisany przez ludzi jest kodowany w szablonie, a to jest druga zasuwa.
3. Plik wysłanej wersji powstaje raz, w tle, i zostaje. Podglądy robią się na żądanie, najwyżej dwa naraz. Długość oferty ma granicę, bo wydruk zajmuje procesor.

## Odrzucone

- **Przeglądarka bez okna (Playwright, Chromium).** Wierny obraz, ale setki megabajtów na serwerze i program, który umie otworzyć każdy adres.
- **ReportLab.** Bez bibliotek systemowych, ale układ pisze się w kodzie, współrzędna po współrzędnej. Każda zmiana wyglądu to programista.
- **Druk ze strony w przeglądarce klienta.** Każdy dostałby inny plik, a my nie wiedzielibyśmy jaki.

## Skutki

- Na serwerze potrzebne są biblioteki Pango, fontconfig, HarfBuzz i HarfBuzz-Subset (pakiety systemowe) i zapisywalny `/tmp`. Lista jest w opisie kroku 0.15.
- Na Windowsie ich nie ma. System działa, a prośba o PDF kończy się jasnym błędem 503 (`pdf_engine_missing`). Testy prawdziwego PDF biegną wtedy tylko w CI.
- Dochodzą biblioteki pomocnicze (m.in. `fonttools`, `pillow`, `pydyf`). Pilnuje ich `make check-deps`, jak reszty.
- WeasyPrint nie uruchamia skryptów, więc wydruk nie może mieć wykresów z JavaScriptu.

## Jak sprawdzimy

Test czyta tekst z prawdziwego PDF, szuka w nim polskich znaków i sprawdza, że nie ma kosztów. Drugi podsuwa obcy adres i ścieżkę do pliku i sprawdza, że silnik ich nie otworzył (`backend/tests/security/test_offer_pdf.py`).
