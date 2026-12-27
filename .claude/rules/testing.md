---
paths:
  - "backend/**/tests/**"
  - "backend/tests/**"
  - "frontend/**/*.test.{ts,tsx}"
  - "frontend/e2e/**"
  - "shared/test-vectors/**"
---

# Reguły testów

- TDD: test najpierw, uruchom i zobacz czerwony z właściwego powodu, dopiero potem kod.
- Nazwa opisuje zachowanie: `test_<co>_<kiedy>` / `it("ukrywa cenę zakupu w ofercie dla klienta")`.
- AAA z pustymi liniami. Jedno pojęcie na test. Bez `if` i pętli liczących oczekiwania (`parametrize` / `it.each`).
- Nie mockujemy własnego kodu ani ORM. Porty mają fakes (`FixedClock`, `InMemoryMailer`, `FakeSubiekt`, `FakeGus`, `FakeAi`). Sieć zewnętrzna: zapisane odpowiedzi.
- Testy domeny bez bazy. `@pytest.mark.django_db` tylko w integracyjnych i API.
- **Szybkość jest wymaganiem.** Test, który trwa ponad 1 s, dostaje znacznik `slow` z komentarzem `why:` albo zostaje przyspieszony. Testy `slow` i `e2e` nie biegną w PR.
- Testy muszą działać równolegle (`pytest -n auto`) i w kilku worktree naraz: żadnych stałych portów, plików w katalogu repozytorium ani wspólnej nazwy bazy.
- Dane przez factory_boy i budowniczych. Czas przez `time-machine`. Tylko zmyślone firmy, osoby, NIP-y z poprawną sumą kontrolną i numery telefonów z puli testowej.
- Pieniądze i dni robocze: dodaj przypadek do `shared/test-vectors/*.json`, nie tylko do jednego testu.
- Publiczne wyjścia (Strefa, oferta z linku, PDF, mail): test, że nie zawierają pól `purchase`, `profit`, `margin`, `supplier`, `internal_note`.
- Uprawnienia: dla każdej komendy test „osoba bez prawa dostaje odmowę, także gdy zna identyfikator”.
- Zdarzenia: dla każdej komendy test, że powstał wpis w dzienniku z właściwym sprawcą.
- E2E (Playwright): tylko ścieżki z `docs/11-strategia-testow.md` §5. Nowa ścieżka wymaga uzasadnienia w PR.
- Nie wyłączaj ani nie osłabiaj istniejących testów, żeby przeszły. Napraw przyczynę. Test niestabilny naprawiamy od razu albo usuwamy z opisem w PR, nigdy nie ponawiamy do skutku.
