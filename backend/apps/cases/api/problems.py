from apps.cases.application import errors
from apps.cases.application.saved_views import MOST_VIEWS
from core.api.problems import ProblemType, register_problem

_PROBLEMS = {
    errors.CaseTitleMissingError: ProblemType(400, "Napisz, o co chodzi."),
    errors.CaseOwnerMissingError: ProblemType(400, "Wskaż opiekuna, który zrobi następny krok."),
    errors.CaseNextStepMissingError: ProblemType(400, "Podaj następny krok i termin."),
    errors.CaseNextStepInThePastError: ProblemType(400, "Termin następnego kroku już minął."),
    errors.CaseOwnerWithoutAccessError: ProblemType(400, "Ta osoba nie widzi spraw tej linii."),
    errors.CaseCustomerOfOtherLineError: ProblemType(
        400, "Klient nie ma tej linii na karcie. Najpierw ją dopisz."
    ),
    errors.CaseCustomerHiddenError: ProblemType(
        409, "Sprawa ma klienta, którego nie widzisz. Zmieni go osoba, która go widzi."
    ),
    errors.CaseTextTooLongError: ProblemType(400, "Ten tekst jest za długi. Skróć go."),
    errors.ProcessMissingError: ProblemType(
        400, "Ta linia nie ma jeszcze etapów dla takiej sprawy."
    ),
    errors.InvalidCaseValueError: ProblemType(400, "Wartość to kwota w złotych, od zera."),
    errors.ReportedInTheFutureError: ProblemType(400, "Zgłoszenie nie może być z przyszłości."),
    errors.ReportedTooLongAgoError: ProblemType(400, "Ta data jest za dawna. Sprawdź rok."),
    errors.StageOfOtherProcessError: ProblemType(400, "Ten etap należy do innego procesu."),
    errors.InvalidAnswerTimeError: ProblemType(
        400, "Odpowiedź była po zgłoszeniu i nie później niż teraz."
    ),
    errors.InvalidOutcomeReasonError: ProblemType(400, "Wybierz powód z listy dla tego wyniku."),
    errors.GateClosedError: ProblemType(
        409, "Czegoś jeszcze brakuje, żeby przejść dalej.", public_details=("missing",)
    ),
    errors.CaseTakenError: ProblemType(409, "Ktoś już wziął tę sprawę.", public_details=("owner",)),
    errors.CaseNotTakenError: ProblemType(409, "Najpierw weź tę sprawę."),
    errors.CaseChangedError: ProblemType(409, "Ktoś to właśnie zmienił. Wczytaj ponownie."),
    errors.CaseUnchangedError: ProblemType(409, "Nic się nie zmieniło."),
    errors.CaseClosedError: ProblemType(409, "Ta sprawa jest zamknięta."),
    errors.CaseOpenError: ProblemType(409, "Ta sprawa jest otwarta."),
    errors.TooManySavedViewsError: ProblemType(
        409, f"Masz już {MOST_VIEWS} widoków. Usuń któryś, żeby zapisać nowy."
    ),
    errors.CaseAnsweredError: ProblemType(409, "Pierwsza odpowiedź jest już zapisana."),
}


def register_problems() -> None:
    for error, problem in _PROBLEMS.items():
        register_problem(error, problem)
