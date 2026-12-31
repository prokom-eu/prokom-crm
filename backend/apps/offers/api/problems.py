from apps.offers.application import errors
from apps.offers.domain.content import MOST_VARIANTS, OfferVariantsError
from apps.offers.domain.pricing import (
    InvalidDiscountError,
    InvalidPriceError,
    InvalidQuantityError,
)
from core.api.problems import ProblemType, register_problem
from core.domain.money import InvalidAmountError, UnknownVatRateError

_PROBLEMS = {
    OfferVariantsError: ProblemType(
        400, f"Zestaw ma jeden wariant, a porównanie do {MOST_VARIANTS}."
    ),
    errors.CatalogItemMissingError: ProblemType(
        400, "Tego produktu albo usługi nie ma już w katalogu tej linii."
    ),
    errors.OfferCurrencyError: ProblemType(400, "Oferta jest w złotych."),
    errors.OfferIssuerError: ProblemType(400, "Ta osoba nie przygotowuje ofert tej linii."),
    errors.OfferLineNameMissingError: ProblemType(400, "Każda pozycja musi mieć nazwę."),
    errors.OfferLinePriceMissingError: ProblemType(400, "Podaj cenę każdej pozycji."),
    errors.OfferLineUnknownError: ProblemType(
        400, "Tej pozycji nie ma w ofercie. Wczytaj ją ponownie."
    ),
    errors.OfferTextTooLongError: ProblemType(400, "Ten tekst jest za długi. Skróć go."),
    errors.OfferValidTooLongError: ProblemType(400, "Oferta może być ważna najwyżej rok."),
    InvalidDiscountError: ProblemType(400, "Rabat to procent od 0 do 100."),
    InvalidPriceError: ProblemType(400, "Cena nie może być ujemna."),
    InvalidQuantityError: ProblemType(400, "Ilość musi być większa od zera."),
    InvalidAmountError: ProblemType(400, "Ta kwota jest za duża."),
    UnknownVatRateError: ProblemType(400, "Nie ma takiej stawki VAT."),
    errors.OfferCaseClosedError: ProblemType(409, "Ta sprawa jest zamknięta."),
    errors.OfferChangedError: ProblemType(409, "Ktoś właśnie zmienił tę ofertę."),
    errors.OfferFrozenError: ProblemType(
        409, "Klient ma już tę wersję. Zmiana wymaga nowej wersji."
    ),
}


def register_problems() -> None:
    for error, problem in _PROBLEMS.items():
        register_problem(error, problem)
