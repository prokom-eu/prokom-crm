"""How refusals of this module look from outside."""

from core.api.problems import ProblemType, register_problem
from core.auth.api.sessions import ConfirmationRequiredError
from core.auth.application.locking import AccountChangedError
from core.auth.application.login import InvalidCredentialsError, InvalidSecondFactorError
from core.auth.application.passkeys import InvalidPasskeyError
from core.auth.application.passwords import WeakPasswordError
from core.auth.application.ports import BreachCheckUnavailableError
from core.auth.application.throttling import TooManyAttemptsError
from core.auth.application.totp import InvalidCodeError, SecondFactorExistsError


def register_problems() -> None:
    for error, problem in {
        InvalidCredentialsError: ProblemType(400, "Nieprawidłowe dane logowania."),
        InvalidSecondFactorError: ProblemType(400, "Nieprawidłowy kod lub klucz."),
        InvalidCodeError: ProblemType(400, "Nieprawidłowy kod."),
        InvalidPasskeyError: ProblemType(400, "Tego klucza nie można dodać."),
        WeakPasswordError: ProblemType(400, "To hasło jest za słabe.", ["reasons"]),
        BreachCheckUnavailableError: ProblemType(503, "Nie można teraz sprawdzić hasła."),
        ConfirmationRequiredError: ProblemType(403, "Potwierdź, że to Ty."),
        AccountChangedError: ProblemType(401, "Zaloguj się ponownie."),
        SecondFactorExistsError: ProblemType(409, "To konto ma już drugi składnik."),
        TooManyAttemptsError: ProblemType(
            429, "Za dużo prób. Spróbuj ponownie później.", ["retry_after"]
        ),
    }.items():
        register_problem(error, problem)
