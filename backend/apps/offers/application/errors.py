from apps.offers.domain.mailing import WhyNotMailed
from core.domain.errors import DomainError


class OfferCaseClosedError(DomainError, code="offer_case_closed"):
    """Nobody prepares an offer in a case that is over."""


class OfferChangedError(DomainError, code="offer_changed"):
    """Somebody has saved it in the meantime."""


class OfferFrozenError(DomainError, code="offer_frozen"):
    """The customer has this version, so a change needs a new one."""


class OfferWaitingError(DomainError, code="offer_waiting"):
    """The owner of the company reads it now, so the team does not write in it."""


class OfferNotApprovedError(DomainError, code="offer_not_approved"):
    """Carries `way`: how somebody wanted to give it to the customer."""


class OfferPdfKeptError(DomainError, code="offer_pdf_kept"):
    """A version that went out has one file, and it never changes."""


class OfferNotSentError(DomainError, code="offer_not_sent"):
    """Only a version that went out has a file of its own."""


class OfferTooLongToPrintError(DomainError, code="offer_too_long_to_print"):
    """So much text would hold the server for minutes."""


class PrintersBusyError(DomainError, code="printers_busy"):
    """Carries `retry_after` in seconds."""


class OfferLinkUnknownError(DomainError, code="offer_link_unknown"):
    """Says nothing more, so a guess learns nothing."""


class OfferLinkExpiredError(DomainError, code="offer_link_expired"):
    """Carries `valid_until`, `phone` and `email` of the company, and `has_newer`."""


class OfferLinkOverError(DomainError, code="offer_link_over"):
    """The customer has refused. Carries the same, without the day."""


class OfferLinkUnreadableError(DomainError, code="offer_link_unreadable"):
    """The link still opens the offer, but nobody can read its address here any more."""


class OfferLinkHiddenError(DomainError, code="offer_link_hidden"):
    """The page names a customer whom this person may not see."""


class OfferRefusedError(DomainError, code="offer_refused"):
    """The customer has said no to this version, so nobody sends it to them again."""


class OfferReplacedError(DomainError, code="offer_replaced"):
    """The customer has already got a newer version."""


class MailOffError(DomainError, code="mail_off"):
    """Nobody has set the mailbox yet."""


class MailAddressError(DomainError, code="mail_address"):
    """Exactly one address that looks like one."""


class MailEmptyError(DomainError, code="mail_empty"):
    """A subject and a text are needed."""


class MailNotWaitingError(DomainError, code="mail_not_waiting"):
    """Sent already, or given up."""


class MailLostError(DomainError, code="mail_lost"):
    """Trying again would not help, or could bring the customer the same offer twice."""

    def __init__(self, why: WhyNotMailed) -> None:
        super().__init__()
        self.why = why


class TooManyMailsError(DomainError, code="too_many_mails"):
    """Carries `retry_after` in seconds."""


class MailUnavailableError(DomainError, code="mail_unavailable"):
    """Not now; the system tries again."""


class PdfEngineMissingError(DomainError, code="pdf_engine_missing"):
    """This computer has no Pango, which WeasyPrint needs."""


class OfferNeedsNoApprovalError(DomainError, code="offer_needs_no_approval"):
    """A quick offer goes out at once."""


class OfferNoteMissingError(DomainError, code="offer_note_missing"):
    """Nobody can correct an offer without knowing what is wrong."""


class DeputyError(DomainError, code="offer_deputy"):
    """This person does not prepare offers, or already approves them."""


class DeputyDaysError(DomainError, code="offer_deputy_days"):
    """The last day has already passed or is too far away."""


class DeputyMissingError(DomainError, code="offer_deputy_missing"):
    """Somebody has already ended it, or it was never there."""


class OfferTextTooLongError(DomainError, code="offer_text_too_long"):
    pass


class OfferCustomerChangedError(DomainError, code="offer_customer_changed"):
    """The case has got another customer, so somebody has to say whose the offer is."""


class OfferValidTooLongError(DomainError, code="offer_valid_too_long"):
    """Nobody promises a price for longer than a year."""


class OfferIssuerError(DomainError, code="offer_issuer"):
    """This person does not prepare offers of this line."""


class OfferLineUnknownError(DomainError, code="offer_line_unknown"):
    """This version has no such line, or it came twice."""


class OfferLineNameMissingError(DomainError, code="offer_line_name_missing"):
    pass


class OfferLinePriceMissingError(DomainError, code="offer_line_price_missing"):
    pass


class OfferCurrencyError(DomainError, code="offer_currency"):
    """Offers are in zlotys."""


class CatalogItemMissingError(DomainError, code="offer_catalog_item_missing"):
    """The catalog has no such product, or the price list of this line no such service."""


class OfferEmptyError(DomainError, code="offer_empty"):
    """A variant has nothing to pay for."""


class OfferOutdatedError(DomainError, code="offer_outdated"):
    """The last day of this offer has passed."""


class OfferStillValidError(DomainError, code="offer_still_valid"):
    """The customer may still accept it today."""


class OfferVariantMissingError(DomainError, code="offer_variant_missing"):
    """Nobody said which of the compared variants the customer takes."""


class NothingToTellError(DomainError, code="offer_nothing_to_tell"):
    """No new step of the countdown has come."""


class OfferAlreadyOpenedError(DomainError, code="offer_already_opened"):
    """Only the first time counts."""


class OfferReasonMissingError(DomainError, code="offer_reason_missing"):
    """Another reason than those on the list needs words."""


class OfferAnswerDueError(DomainError, code="offer_answer_due"):
    """The customer waits until some moment ahead, and not longer than for three months."""


class UnapprovedSeenError(DomainError, code="offer_unapproved_seen"):
    """Nothing to mark: it went out with an approval, or somebody has already seen it."""


class OwnUnapprovedError(DomainError, code="offer_unapproved_own"):
    """Whoever has sent an offer without the owner does not take it off the list of the owner."""


class OfferTooManyLinesError(DomainError, code="offer_too_many_lines"):
    pass


class OfferLineChangedError(DomainError, code="offer_line_changed"):
    """Somebody has changed this line or taken it off, since the person last saw it."""


class OfferTakenError(DomainError, code="offer_taken"):
    """Somebody else leads it. The answer brings the offer, and with it their name."""


class OfferUnchangedError(DomainError, code="offer_unchanged"):
    """This person already does what they ask for."""


class OfferNotLeadError(DomainError, code="offer_not_lead"):
    """Only whoever leads the offer decides about it, or whoever approves."""


class OfferPersonError(DomainError, code="offer_person"):
    """Not somebody who works with offers of this line."""


class OfferCommentEmptyError(DomainError, code="offer_comment_empty"):
    pass
