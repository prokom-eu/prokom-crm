from core.actions.application.context import HumanOnlyError
from core.actions.application.idempotency import KeyReusedError, MissingKeyError
from core.api.problems import ProblemType, register_problem


def register_problems() -> None:
    register_problem(HumanOnlyError, ProblemType(403, "Tę czynność może wykonać tylko człowiek."))
    register_problem(
        MissingKeyError, ProblemType(400, "Brakuje poprawnego nagłówka Idempotency-Key.")
    )
    register_problem(
        KeyReusedError,
        ProblemType(409, "Ten klucz był już użyty z innymi danymi."),
    )
