from apps.capture.application import errors
from core.api.problems import ProblemType, register_problem

_PROBLEMS = {
    errors.DraftTooLongError: ProblemType(400, "Ten tekst jest za długi. Skróć go."),
    errors.ReasonMissingError: ProblemType(400, "Napisz, dlaczego odrzucasz ten szkic."),
    errors.TwoCustomersError: ProblemType(400, "Wybierz klienta albo dodaj nowego, nie oba."),
    errors.ResultTurnedOffError: ProblemType(
        409, "Ta część systemu jest wyłączona. Szkic zostaje na liście."
    ),
    errors.HolderWithoutAccessError: ProblemType(400, "Ta osoba nie może kończyć szkiców."),
    errors.OtherPersonError: ProblemType(
        409, "Ten zapis zrobił ktoś inny. Zaloguj się na jego konto."
    ),
    errors.NothingToRemindError: ProblemType(409, "O tym szkicu nie trzeba już przypominać."),
    errors.DraftClosedError: ProblemType(409, "Ten szkic jest już zamknięty."),
    errors.DraftChangedError: ProblemType(409, "Ktoś to właśnie zmienił. Wczytaj ponownie."),
    errors.DraftUnchangedError: ProblemType(409, "Nic się nie zmieniło."),
}


def register_problems() -> None:
    for error, problem in _PROBLEMS.items():
        register_problem(error, problem)
