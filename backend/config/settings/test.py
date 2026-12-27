"""Automated tests (local and CI). Every value has a local default, so no .env file is needed."""

from config.worktree import database_name

from .base import *

DEBUG = False
SECRET_KEY = "test-only-insecure-key"  # pragma: allowlist secret
ALLOWED_HOSTS = ["testserver"]

# why: a separate name, so DATABASE_URL left in a shell never points tests at a real server.
DATABASES = {"default": env.db("TEST_DATABASE_URL", default=LOCAL_DATABASE_URL)}
# why: worktrees share one PostgreSQL; pytest-xdist adds its own suffix for every process.
DATABASES["default"]["TEST"] = {"NAME": database_name(BASE_DIR.parent)}

# why: tasks run inside the test process, so tests need no broker and see the result at once.
CELERY_BROKER_URL = "memory://"
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
