---
paths:
  - "backend/**/*.py"
---

# Reguły backendu (Python / Django)

- Python z typami wszędzie; `mypy` strict dla całego backendu (bez migracji).
- Warstwy klocka: `domain/` (czysty Python) ← `application/` (przypadki użycia, porty) ← `infrastructure/` (adaptery) i `api/` (cienkie DRF). Zależności idą tylko do środka.
- Value objects: `@dataclass(frozen=True, slots=True)` z walidacją w `__post_init__`. Enumy zamiast stringów.
- Funkcje do 20 linii (twardy limit 40), do 3 argumentów pozycyjnych (reszta po `*`), bez argumentów-flag, jeden poziom abstrakcji.
- Przypadek użycia: `application/commands.py` (zapis, dekorator `@command`, który otwiera transakcję) i `application/queries.py` (odczyt, `select_related` / `prefetch_related`, zwraca DTO). Widok DRF tylko go wywołuje.
- Każda komenda ma `@command` z `core.actions.application.command`: nazwę, opis, prawo, zdarzenie, `idempotent=True` tam, gdzie tworzy rekord lub coś wysyła (wtedy zwraca tylko `UUID` albo nic), i `human_only=True` według `docs/05` §4. Zdarzenie zapisuje przez `ctx.record(...)`, prawo do rekordu sprawdza przez `ctx.require_object(...)`. Przykład dla testów fundamentu dopisz w `tests/fundamentals/test_every_action.py`.
- Inny klocek wołasz przez jego `application/` (publiczne funkcje) albo reagujesz na jego zdarzenie. Import cudzego `models.py`, `domain` albo `infrastructure` to błąd (test architektury).
- Zewnętrzny świat przez porty (`application/ports.py`, `typing.Protocol`). Domyślne implementacje składa `config/container.py`. W testach fakes.
- Zadania Celery cienkie, idempotentne, przyjmują ID. Uruchamiane przez `transaction.on_commit`.
- Wyjątki domenowe dziedziczą po `core.domain.errors.DomainError` i niosą dane. Mapowanie na Problem Details w jednym handlerze DRF.
- Czas: domena dostaje `Clock`. `timezone.now()` tylko w `SystemClock`. Daty zawsze aware, strefa Europe/Warsaw do prezentacji.
- Pieniądze: `core.domain.money.Money` (Decimal, 2 miejsca, ROUND_HALF_UP). Z plików i API wczytuj przez `Decimal(str(x))`. Nigdy `float`.
- Nowy endpoint: uprawnienie jawnie, schemat drf-spectacular, test 401/403/kształt odpowiedzi, `django_assert_max_num_queries` dla list.
- Serializery dla klienta (Strefa, oferta z linku, PDF) tylko w `api/public_serializers.py`. Patrz reguła `public-api.md`.
- Każde pole modelu, także `id` i techniczne, dostaje klasę danych (`core/dataclass/fields.py`): publiczne, wewnętrzne, poufne, nigdy dla AI. Wzór: `name = internal(models.CharField(...))`. Bez oznaczenia test rdzenia nie przejdzie.
- Logi: structlog, bez danych osobowych (maskuj telefon i e-mail).
