from apps.offers.application import errors
from apps.offers.domain.content import MOST_VARIANTS, OfferVariantsError
from apps.offers.domain.pricing import (
    InvalidDiscountError,
    InvalidPriceError,
    InvalidQuantityError,
)
from apps.offers.domain.states import OfferStateError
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
    errors.OfferVariantMissingError: ProblemType(400, "Wskaż wariant, który bierze klient."),
    errors.OfferCustomerChangedError: ProblemType(
        409, "Sprawa ma teraz innego klienta niż ta oferta. Przygotuj ofertę dla niego."
    ),
    errors.OfferPdfKeptError: ProblemType(409, "Ta wersja ma już swój plik PDF."),
    errors.OfferNotSentError: ProblemType(409, "Ta wersja nie jest jeszcze wysłana."),
    errors.OfferTooLongToPrintError: ProblemType(
        409, "Oferta jest za długa na wydruk. Skróć opisy albo podziel ją na dwie."
    ),
    errors.PrintersBusyError: ProblemType(
        429, "Kilka wydruków robi się naraz. Spróbuj za chwilę.", ["retry_after"]
    ),
    errors.OfferLinkUnknownError: ProblemType(404, "Nie ma takiej oferty."),
    errors.OfferLinkExpiredError: ProblemType(
        410, "Ta oferta straciła ważność.", ["valid_until", "phone", "email", "has_newer"]
    ),
    errors.OfferLinkOverError: ProblemType(
        410, "Ta oferta straciła ważność.", ["phone", "email", "has_newer"]
    ),
    errors.OfferLinkUnreadableError: ProblemType(
        409, "Nie da się już odczytać tego linku. Zrób nową wersję oferty."
    ),
    errors.OfferLinkHiddenError: ProblemType(
        403, "Nie widzisz klienta tej oferty, więc nie możesz dać linku do niej."
    ),
    errors.OfferRefusedError: ProblemType(
        409, "Klient odmówił tej oferty. Przygotuj nową wersję i wyślij ją."
    ),
    errors.OfferReplacedError: ProblemType(
        409, "Klient ma już nowszą wersję tej oferty. Wyślij tamtą."
    ),
    errors.TooManyMailsError: ProblemType(
        429, "Za dużo maili w krótkim czasie. Spróbuj później.", ["retry_after"]
    ),
    errors.MailOffError: ProblemType(
        409, "Wysyłka maili nie jest jeszcze ustawiona. Skopiuj treść do swojej poczty."
    ),
    errors.MailAddressError: ProblemType(400, "Podaj jeden poprawny adres e-mail."),
    errors.MailEmptyError: ProblemType(400, "Mail musi mieć temat i treść."),
    errors.PdfEngineMissingError: ProblemType(503, "Ten serwer nie umie jeszcze zrobić PDF."),
    errors.OfferNoteMissingError: ProblemType(400, "Napisz, co trzeba poprawić."),
    errors.OfferReasonMissingError: ProblemType(400, "Napisz, dlaczego wysyłasz bez szefa."),
    errors.OfferAnswerDueError: ProblemType(
        400, "Podaj godzinę, która dopiero będzie, najwyżej za 90 dni."
    ),
    errors.OfferAlreadyOpenedError: ProblemType(409, "Szef już otworzył tę ofertę."),
    errors.UnapprovedSeenError: ProblemType(409, "Tej oferty nie ma już na liście."),
    errors.OwnUnapprovedError: ProblemType(
        409, "Tę ofertę wysłałeś bez szefa, więc oznacza ją ktoś inny."
    ),
    errors.NothingToTellError: ProblemType(409, "Nie ma o czym przypomnieć."),
    errors.OfferTooManyLinesError: ProblemType(400, "Oferta ma już 200 pozycji w wariancie."),
    errors.OfferLineChangedError: ProblemType(409, "Ktoś właśnie zmienił tę pozycję."),
    errors.OfferTakenError: ProblemType(409, "Ktoś już prowadzi tę ofertę."),
    errors.OfferUnchangedError: ProblemType(409, "Nic się nie zmieniło."),
    errors.OfferNotLeadError: ProblemType(403, "O tym decyduje osoba, która prowadzi ofertę."),
    errors.OfferPersonError: ProblemType(400, "Ta osoba nie pracuje z ofertami tej linii."),
    errors.OfferCommentEmptyError: ProblemType(400, "Wpisz treść."),
    errors.DeputyError: ProblemType(400, "Ta osoba nie może zatwierdzać ofert w zastępstwie."),
    errors.DeputyDaysError: ProblemType(400, "Zastępstwo trwa najwyżej 60 dni, licząc od dziś."),
    errors.DeputyMissingError: ProblemType(409, "Tego zastępstwa już nie ma."),
    errors.OfferWaitingError: ProblemType(
        409, "Oferta jest u szefa. Cofnij ją, zanim coś zmienisz."
    ),
    errors.OfferNotApprovedError: ProblemType(409, "Ta oferta nie ma jeszcze zgody szefa."),
    errors.OfferNeedsNoApprovalError: ProblemType(409, "Szybka oferta nie czeka na zgodę szefa."),
    errors.OfferEmptyError: ProblemType(409, "Każdy wariant musi mieć choć jedną pozycję z ceną."),
    errors.OfferOutdatedError: ProblemType(409, "Ważność tej oferty już minęła."),
    errors.OfferStillValidError: ProblemType(409, "Ta oferta jest jeszcze ważna."),
    OfferStateError: ProblemType(409, "Na tym etapie oferty nie da się tego zrobić."),
    errors.OfferCaseClosedError: ProblemType(409, "Ta sprawa jest zamknięta."),
    errors.OfferChangedError: ProblemType(409, "Ktoś właśnie zmienił tę ofertę."),
    errors.OfferFrozenError: ProblemType(
        409, "Klient ma już tę wersję. Zmiana wymaga nowej wersji."
    ),
}


def register_problems() -> None:
    for error, problem in _PROBLEMS.items():
        register_problem(error, problem)
