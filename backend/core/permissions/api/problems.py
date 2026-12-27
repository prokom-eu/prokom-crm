from core.api.problems import ProblemType, register_problem
from core.permissions.application.access import AccessDeniedError
from core.permissions.application.records import RecordDeniedError


def register_problems() -> None:
    register_problem(AccessDeniedError, ProblemType(403, "Brak prawa do tej czynności."))
    register_problem(RecordDeniedError, ProblemType(403, "Brak dostępu do tego rekordu."))
