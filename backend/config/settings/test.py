"""Automated tests (local and CI). Every value has a local default, so no .env file is needed."""

from config.worktree import database_name

from .base import *

DEBUG = False
SECRET_KEY = "test-only-insecure-key"  # pragma: allowlist secret
ALLOWED_HOSTS = ["testserver"]

# why: a separate name, so DATABASE_URL left in a shell never points tests at a real server.
# The owner creates the test database; tests/plugins/app_account.py then changes the account.
DATABASES = {"default": env.db("TEST_DATABASE_URL", default=LOCAL_OWNER_DATABASE_URL)}
_app_database = env.db_url_config(LOCAL_DATABASE_URL)
DATABASE_APP_ACCOUNT = {name: _app_database[name] for name in ("USER", "PASSWORD")}
# why: worktrees share one PostgreSQL; pytest-xdist adds its own suffix for every process.
DATABASES["default"]["TEST"] = {"NAME": database_name(BASE_DIR.parent)}

# why: the real cost of Argon2 is there to slow down guessing; tests check that prod keeps it.
PASSWORD_HASHERS = ["tests.fakes.QuickArgon2PasswordHasher"]

# why: tests never ask real services.
BREACH_CHECK_ADAPTER = "tests.fakes.FakeBreachedPasswords"
FILE_STORAGE_ADAPTER = "tests.fakes.MemoryStorage"
# why: a real printout needs Pango and a second; the security tests make a few.
PDF_RENDERER_ADAPTER = "tests.fakes.FakePdf"
MAILER_ADAPTER = "tests.fakes.InMemoryMailer"
# why: the whole system has to work without AI; tests of the gateway turn it on themselves.
AI_MODEL_ADAPTER = ""

# why: tasks run inside the test process, so tests need no broker and see the result at once.
CELERY_BROKER_URL = "memory://"
# why: deliveries of events start by name, so they do not run here; a test calls `deliver_due`.
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
