from core.api.problems import ProblemType, register_problem
from core.files.application.adding import (
    FileTooLargeError,
    InvalidFileNameError,
)
from core.files.application.commands import TooManyFilesError
from core.files.domain.media import FileTypeNotAllowedError


def register_problems() -> None:
    for error, problem in {
        FileTypeNotAllowedError: ProblemType(400, "Dodaj zdjęcie (JPG, PNG, WebP, HEIC) albo PDF."),
        FileTooLargeError: ProblemType(413, "Plik jest za duży."),
        InvalidFileNameError: ProblemType(400, "Zmień nazwę pliku i spróbuj ponownie."),
        TooManyFilesError: ProblemType(
            429, "Za dużo plików naraz. Spróbuj ponownie później.", ["retry_after"]
        ),
    }.items():
        register_problem(error, problem)
