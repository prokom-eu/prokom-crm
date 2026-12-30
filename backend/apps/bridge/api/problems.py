from apps.bridge.application.commands import (
    BatchNumberReusedError,
    ClientExistsError,
    InvalidClientNameError,
    UnknownClientError,
)
from apps.bridge.domain.batches import InvalidBatchError, UnknownBatchFormatError
from core.api.problems import ProblemType, register_problem
from core.domain.errors import DomainError


class BatchTooLargeError(DomainError, code="batch_too_large"):
    pass


def register_problems() -> None:
    for error, problem in {
        InvalidClientNameError: ProblemType(400, "Podaj nazwę komputera, do 100 znaków."),
        ClientExistsError: ProblemType(409, "Komputer o tej nazwie już jest."),
        UnknownClientError: ProblemType(404, "Nie ma takiego komputera."),
        UnknownBatchFormatError: ProblemType(400, "Nieznany rodzaj danych albo wersja formatu."),
        BatchNumberReusedError: ProblemType(409, "Ten numer ma już paczka z inną treścią."),
        InvalidBatchError: ProblemType(400, "Paczki nie da się odczytać."),
        BatchTooLargeError: ProblemType(413, "Paczka jest za duża."),
    }.items():
        register_problem(error, problem)
