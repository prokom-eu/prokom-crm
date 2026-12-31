# PRO-KOM System: komendy deweloperskie.
# `make check` to to samo, co CI: .github/workflows/ci.yml woła cele check-backend,
# check-frontend, check-api-contract i check-secrets. Zmiana tutaj to zmiana pliku wspólnego:
# robi ją tylko sesja prowadząca (docs/15-praca-autonomiczna.md).

# why: na Windows GNU make domyślnie używa cmd.exe; receptury są pisane pod bash (Git for Windows).
ifeq ($(OS),Windows_NT)
SHELL := C:/PROGRA~1/Git/bin/bash.exe
else
SHELL := bash
endif
.SHELLFLAGS := -eu -o pipefail -c

COMPOSE := docker compose -f infra/compose.dev.yml
# Do czasu kroku 0.1 backendu i frontendu nie ma: cele mówią o tym wprost i kończą się powodzeniem,
# żeby pierwsze wypchnięcie zestawu dało zielone CI.
HAS_BACKEND := $(wildcard backend/pyproject.toml)
HAS_FRONTEND := $(wildcard frontend/package.json)
HAS_COMPOSE := $(wildcard infra/compose.dev.yml)
# why: atrapy pozwalają sprawdzić, że ustawienia produkcyjne w ogóle się ładują (bez sekretów).
# Klucz jest długi, bo `check --deploy` odrzuca krótkie.
PROD_CHECK_ENV := DJANGO_SECRET_KEY=$(subst x,check-only-,xxxxxx) DJANGO_ALLOWED_HOSTS=example.test \
	DJANGO_CSRF_TRUSTED_ORIGINS=https://example.test DATABASE_URL=postgres://u:p@127.0.0.1:5432/db \
	CELERY_BROKER_URL=redis://127.0.0.1:6379/0 FILES_ROOT=/var/lib/prokom-crm/files
# Testy w PR: bez wolnych i bez przeglądarki (docs/11-strategia-testow.md).
FAST := not slow and not e2e
# why: uvx nie czyta [tool.uv] z backend/, więc kwarantanna 7 dni jest podana wprost.
QUARANTINE := --exclude-newer "7 days"
DETECT_SECRETS := uvx $(QUARANTINE) --from detect-secrets==1.5.0
# why: bez tokena, żeby skan działał tak samo na komputerze i w CI.
ZIZMOR := env -u GH_TOKEN -u GITHUB_TOKEN uvx $(QUARANTINE) zizmor==1.33.1

.PHONY: setup dev dev-api dev-web dev-worker dev-beat migrate services seed gen-api shots ksiega \
	check check-fast check-agent check-backend check-frontend check-api-contract check-secrets check-workflows check-deps \
	test-slow e2e ci-czasy clean

## Zależności w tym katalogu. Uruchom raz po sklonowaniu i raz w każdym nowym worktree.
setup:
	@node scripts/instaluj-hooki.mjs
ifneq ($(HAS_BACKEND),)
	cd backend && uv sync --locked
	cd agent && uv sync --locked
endif
ifneq ($(HAS_FRONTEND),)
	cd frontend && pnpm install --frozen-lockfile && pnpm gen:api
endif
	@echo "make setup: OK"

## Całe środowisko: usługi w Dockerze, API (:8000), panel (:3000), worker i harmonogram na hoście.
# why: "$(MAKE)" w cudzysłowie, bo ścieżka do make może zawierać spacje (profil użytkownika Windows).
dev: migrate
	"$(MAKE)" -j4 dev-api dev-web dev-worker dev-beat

dev-api:
	cd backend && uv run python manage.py runserver 127.0.0.1:8000

dev-web:
	cd frontend && pnpm dev

# why: --pool=solo, bo domyślna pula prefork nie działa na Windows; produkcja ma własną konfigurację.
dev-worker:
	cd backend && DJANGO_SETTINGS_MODULE=config.settings.dev uv run celery -A config worker --pool=solo --loglevel=info

# why: osobny proces, bo wbudowany w workera (-B) nie działa na Windows.
dev-beat:
	cd backend && DJANGO_SETTINGS_MODULE=config.settings.dev uv run celery -A config beat --loglevel=info

## Migracje lokalnej bazy na koncie właściciela tabel. Aplikacja ma inne, zwykłe konto, które nie
## może zmienić schematu ani dziennika zdarzeń (docs/05 §3); druga komenda tego pilnuje.
migrate: services
	cd backend && uv run python manage.py migrate --settings=config.settings.dev_owner
	cd backend && uv run python manage.py check_database_account

## Postgres i Redis w Dockerze. Jedna instancja obsługuje wszystkie worktree: każdy ma własną bazę testową.
services:
ifneq ($(HAS_COMPOSE),)
	$(COMPOSE) up -d --wait
	$(COMPOSE) exec -T postgres psql -q -v ON_ERROR_STOP=1 -U prokom -d prokom < infra/dev-database-account.sql
else
	@echo "services: infra/compose.dev.yml powstaje w kroku 0.1."
endif

## Zmyślone dane ćwiczebne (nigdy prawdziwe).
seed:
	cd backend && uv run python manage.py seed_demo && uv run python manage.py seed_catalog && uv run python manage.py seed_day

## Szybka pętla: tylko to, czego dotyczy zmiana.
check-fast:
	node scripts/check-fast.mjs

## To samo co CI. Przed każdym PR.
check: check-backend check-frontend check-api-contract check-secrets check-workflows
	@echo "make check: OK"

## Program w firmie: osobny projekt Pythona, bo działa na innym komputerze niż CRM (docs/08 §2).
# why: `uv run` samo doinstaluje zależności, więc CI nie potrzebuje osobnego kroku.
check-agent:
	cd agent && uv run --locked ruff check . && uv run --locked ruff format --check .
	cd agent && uv run --locked mypy .
	cd agent && uv run --locked pytest -q

## Progi pokrycia (docs/11 §6): całość >= 85% (pyproject.toml); domena >= 95% i pieniądze 100%,
## osobno dla linii i gałęzi (scripts/progi-pokrycia.mjs).
check-backend: services check-agent
ifeq ($(HAS_BACKEND),)
	@echo "check-backend: backend powstaje w kroku 0.1, nic do sprawdzenia."
else
	cd backend && uv run ruff check . && uv run ruff format --check .
	cd backend && uv run mypy .
	cd backend && uv run lint-imports --no-cache
	cd backend && uv run python manage.py makemigrations --check --dry-run --settings=config.settings.test
	cd backend && uv run pytest -q -n auto -m "$(FAST)" --cov --cov-branch --durations=20
	cd backend && uv run coverage json -q -o - | node ../scripts/progi-pokrycia.mjs
	cd backend && $(PROD_CHECK_ENV) uv run python manage.py check --deploy --fail-level WARNING --settings=config.settings.prod
endif

check-frontend:
ifeq ($(HAS_FRONTEND),)
	@echo "check-frontend: frontend powstaje w kroku 0.1, nic do sprawdzenia."
else
	cd frontend && pnpm gen:api
	cd frontend && pnpm lint && pnpm format:check && pnpm typecheck
	cd frontend && pnpm test:coverage
	cd frontend && pnpm build
endif

## Kontrakt API: shared/openapi.yaml w repozytorium musi odpowiadać backendowi.
## Typy TypeScript powstają z tego pliku (pnpm gen:api) i nie są commitowane.
check-api-contract:
ifeq ($(HAS_BACKEND),)
	@echo "check-api-contract: backend powstaje w kroku 0.1, nic do sprawdzenia."
else
	cd backend && uv run python manage.py spectacular --file ../shared/openapi.yaml --validate --fail-on-warn --settings=config.settings.test
	git diff --exit-code -- shared/openapi.yaml
endif

## Sekrety i pliki z prywatne/: nie mogą trafić do repozytorium. Najpierw testy samej blokady.
check-secrets:
	node --test scripts/tests/*.test.mjs
	node scripts/blokada-prywatne.mjs tracked
	git ls-files -z | xargs -0 $(DETECT_SECRETS) detect-secrets-hook --baseline .secrets.baseline

## Workflow GitHub Actions: przypięte akcje, najmniejsze prawa, brak wstrzyknięć (docs/21 §5).
check-workflows:
	$(ZIZMOR) --offline --min-severity medium .github

## Znane podatności w bibliotekach. Uruchom po każdej zmianie zależności; w nocy robi to nightly.yml.
check-deps:
ifneq ($(HAS_BACKEND),)
	cd backend && uv export --locked --no-emit-project --format requirements-txt -o .audit-requirements.txt && uvx $(QUARANTINE) pip-audit@2.10.1 --strict -r .audit-requirements.txt
	cd agent && uv export --locked --no-emit-project --format requirements-txt -o .audit-requirements.txt && uvx $(QUARANTINE) pip-audit@2.10.1 --strict -r .audit-requirements.txt
endif
ifneq ($(HAS_FRONTEND),)
	cd frontend && pnpm audit --prod --audit-level high
endif
	@echo "make check-deps: OK"

## Po zmianie endpointu: nowy kontrakt i typy dla frontendu.
gen-api:
	cd backend && uv run python manage.py spectacular --file ../shared/openapi.yaml --validate --fail-on-warn
	cd frontend && pnpm gen:api

## Testy wolne i w przeglądarce. Poza PR: biegną po scaleniu do main i w nocy.
test-slow: services
	cd backend && uv run pytest -q -m slow

e2e: migrate
	cd frontend && pnpm e2e

## Zrzuty ekranów 1440 i 390 px do porównania z prywatne/ekrany/.
shots: migrate
	cd frontend && pnpm shots

## Ile naprawdę trwa CI i scalanie (docs/13-ci-cd-i-pr.md §7).
ci-czasy:
	node scripts/ci-czasy.mjs

## Składa całą dokumentację w jeden plik ksiega-prokom-crm.md (generowany, poza repozytorium).
ksiega:
	node scripts/ksiega.mjs

## Usuwa pamięci podręczne i wyniki budowania (bezpieczne: nic z kodu ani danych).
clean:
	node -e "for (const d of ['frontend/.next','frontend/coverage','frontend/playwright-report','frontend/test-results','backend/.pytest_cache','backend/htmlcov','backend/.mypy_cache','backend/.ruff_cache','backend/.coverage','agent/.pytest_cache','agent/.mypy_cache','agent/.ruff_cache','agent/.coverage']) require('node:fs').rmSync(d,{recursive:true,force:true})"
