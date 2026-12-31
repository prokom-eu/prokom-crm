from apps.tasks.application import errors
from core.api.problems import ProblemType, register_problem

_PROBLEMS = {
    errors.TextMissingError: ProblemType(400, "Napisz, co trzeba zrobić."),
    errors.TextTooLongError: ProblemType(400, "Ten tekst jest za długi. Skróć go."),
    errors.DeadlineInThePastError: ProblemType(400, "Ten termin już minął."),
    errors.DeadlineTooFarError: ProblemType(400, "Ten termin jest za odległy. Sprawdź rok."),
    errors.TooManyMentionedError: ProblemType(400, "Za dużo osób naraz. Wskaż najwyżej 20."),
    errors.UnknownContactError: ProblemType(400, "Ten klient nie ma takiej osoby."),
    errors.PersonWithoutAccessError: ProblemType(400, "Ta osoba nie widzi sprawy albo klienta."),
    errors.UnknownSubjectError: ProblemType(400, "Do tego nie da się dodać zadania."),
    errors.TaskDoneError: ProblemType(409, "To zadanie jest już zrobione."),
    errors.TaskChangedError: ProblemType(409, "Ktoś to właśnie zmienił. Wczytaj ponownie."),
    errors.TaskUnchangedError: ProblemType(409, "Nic się nie zmieniło."),
    errors.TaskNotNewError: ProblemType(
        409, "Tego zadania nie da się już cofnąć. Możesz je zmienić albo zakończyć."
    ),
    errors.PromiseKeptError: ProblemType(409, "Ta obietnica jest już dotrzymana."),
}


def register_problems() -> None:
    for error, problem in _PROBLEMS.items():
        register_problem(error, problem)
