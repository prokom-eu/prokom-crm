"""Stand-ins for the outside world, chosen in config/settings/test.py."""

from django.contrib.auth.hashers import Argon2PasswordHasher

from core.auth.application.ports import BreachCheckUnavailableError

BREACHED_PASSWORD = "correct horse battery staple"
UNCHECKABLE_PASSWORD = "the service is down for this one"


class QuickArgon2PasswordHasher(Argon2PasswordHasher):
    time_cost = 1
    memory_cost = 8
    parallelism = 1


class FakeBreachedPasswords:
    def contains(self, password: str) -> bool:
        if password == UNCHECKABLE_PASSWORD:
            raise BreachCheckUnavailableError
        return password == BREACHED_PASSWORD
