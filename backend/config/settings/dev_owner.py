"""Migrations of the local database (`make migrate`): development on the account of the owner."""

from .dev import *

DATABASES = {"default": env.db("DATABASE_OWNER_URL", default=LOCAL_OWNER_DATABASE_URL)}
