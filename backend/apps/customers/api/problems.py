from apps.customers.application import errors
from apps.customers.domain import identity
from core.api.problems import ProblemType, register_problem

_PROBLEMS = {
    identity.InvalidNipError: ProblemType(400, "Ten NIP jest nieprawidłowy."),
    identity.InvalidRegonError: ProblemType(400, "Ten REGON jest nieprawidłowy."),
    identity.InvalidPhoneError: ProblemType(400, "Ten numer telefonu jest nieprawidłowy."),
    identity.InvalidEmailError: ProblemType(400, "Ten adres e-mail jest nieprawidłowy."),
    errors.NameMissingError: ProblemType(400, "Podaj nazwę klienta."),
    errors.LineMissingError: ProblemType(400, "Wybierz choć jedną linię."),
    errors.NotYourLineError: ProblemType(400, "Nie masz dostępu do tej linii."),
    errors.OwnerWithoutAccessError: ProblemType(400, "Ta osoba nie zobaczyłaby karty."),
    errors.PersonEmptyError: ProblemType(400, "Podaj imię, telefon albo e-mail."),
    errors.CityMissingError: ProblemType(400, "Podaj miejscowość."),
    errors.PointsAtItselfError: ProblemType(400, "Klient nie może wskazywać sam siebie."),
    errors.SameCardError: ProblemType(400, "To ta sama karta."),
    errors.InvalidConsentError: ProblemType(400, "Podaj wersję treści i datę zgody."),
    errors.ConsentWithoutAddressError: ProblemType(400, "Ta osoba nie ma telefonu albo e-maila."),
    errors.ConsentOlderThanWithdrawalError: ProblemType(
        400, "Ta osoba cofnęła zgodę później, niż ją wtedy dała."
    ),
    errors.ConsentForOtherAddressError: ProblemType(
        409, "Ta osoba ma już inny telefon albo e-mail. Wczytaj kartę ponownie."
    ),
    errors.PointerHiddenError: ProblemType(
        409, "Tu jest już klient, którego nie widzisz. Zmieni go osoba z dostępem."
    ),
    errors.CustomerChangedError: ProblemType(409, "Ktoś zmienił tę kartę. Wczytaj ją ponownie."),
    errors.CustomerClosedError: ProblemType(409, "Ta karta jest połączona albo w archiwum."),
    errors.NothingChangedError: ProblemType(409, "Nic się nie zmieniło."),
    errors.MergeCannotBeUndoneError: ProblemType(409, "Tego połączenia nie da się już cofnąć."),
    errors.DuplicateDecidedError: ProblemType(409, "Ktoś już o tym zdecydował."),
    errors.ConsentExistsError: ProblemType(409, "Ta zgoda już jest."),
    errors.ConsentWithdrawnError: ProblemType(409, "Ta zgoda jest już cofnięta."),
}


def register_problems() -> None:
    for error, problem in _PROBLEMS.items():
        register_problem(error, problem)
