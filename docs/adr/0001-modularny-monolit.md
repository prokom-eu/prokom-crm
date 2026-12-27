# ADR 0001: Modularny monolit Django i jedna aplikacja Next.js

**Status:** obowiązuje · **Data:** 2026-12-27 · **Decyzja:** Krystian Potaczek

## Kontekst

System obejmuje całą firmę: klientów, sprawy, oferty, zlecenia, terminy, czas pracy i dwie Strefy. Buduje go i utrzymuje jedna osoba. Wygrana oferta zmienia naraz sprawę, zamówienie, klienta i powiadomienia.

## Decyzja

Jedno repozytorium i jedna baza PostgreSQL. Backend: Python, Django 5.2 LTS, Django REST Framework, Celery i Redis. Ekrany: jedna aplikacja Next.js z dwoma wejściami, panel i Strefa. Moduły (klocki) mają wyraźne granice, pilnowane narzędziami. Ten sam kod działa jako kilka procesów. Dokładne wersje języków i bibliotek zapisuje krok 0.1 w tym pliku.

## Konsekwencje

- Jedna transakcja zamiast uzgadniania danych między serwisami.
- Jedno wdrożenie, jedna kopia zapasowa, jeden zestaw testów.
- Granice klocków trzeba pilnować automatycznie, bo nic poza narzędziami ich nie wymusza.
- Django 5.2 LTS ma poprawki bezpieczeństwa do kwietnia 2028; przejście na kolejną wersję LTS planujemy po jej wydaniu.

## Alternatywy odrzucone

- Mikroserwisy: spójność trzeba by budować ręcznie, a utrzymuje to jedna osoba.
- FastAPI jako cały backend: logowanie, uprawnienia, migracje i panel administracyjny do złożenia samemu.
- Django Ninja: wzorce i testy są już w DRF.
- React z Vite: wystarczyłby do panelu, ale strony firmy i Strefa stoją na Next.js.
- Elasticsearch, MongoDB, Kafka, RabbitMQ: kolejne serwery bez zysku przy tej skali.

## Jak sprawdzimy, że decyzja była dobra

Sprawdzian po fali 1A: klocek Czas pracy da się dołożyć bez zmiany kodu ofert. Jeśli nie, poprawiamy granice przed falą 2.
