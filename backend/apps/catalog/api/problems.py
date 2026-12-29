from apps.catalog.application import errors
from core.api.problems import ProblemType, register_problem
from core.domain.money import UnknownVatRateError

_PROBLEMS = {
    errors.CatalogNameMissingError: ProblemType(400, "Podaj nazwę."),
    errors.UnitMissingError: ProblemType(400, "Podaj jednostkę, np. szt."),
    errors.InvalidAmountOfMoneyError: ProblemType(400, "Kwota nie może być ujemna."),
    errors.PriceEndsTooEarlyError: ProblemType(400, "Cena kończy się, zanim się zacznie."),
    errors.ServiceNotInPolishMoneyError: ProblemType(400, "Cennik usług jest w złotych."),
    errors.RateInThePastError: ProblemType(400, "Nowa stawka może obowiązywać od dziś."),
    errors.BundleEmptyError: ProblemType(400, "Dodaj do zestawu choć jedną pozycję."),
    errors.BundleItemError: ProblemType(400, "Każda pozycja to jeden produkt albo usługa."),
    errors.BundleNameTakenError: ProblemType(409, "Zestaw o tej nazwie już jest."),
    errors.CatalogChangedError: ProblemType(409, "Ktoś to właśnie zmienił. Wczytaj ponownie."),
    errors.CatalogUnchangedError: ProblemType(409, "Nic się nie zmieniło."),
    errors.InvalidImportError: ProblemType(
        400, "W pliku są błędy. Niczego nie wczytano.", public_details=("reasons",)
    ),
    UnknownVatRateError: ProblemType(400, "Nie ma takiej stawki VAT."),
}


def register_problems() -> None:
    for error, problem in _PROBLEMS.items():
        register_problem(error, problem)
