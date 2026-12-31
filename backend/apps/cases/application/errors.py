from core.domain.errors import DomainError


class CaseTitleMissingError(DomainError, code="case_title_missing"):
    pass


class CaseOwnerMissingError(DomainError, code="case_owner_missing"):
    """A next step without anybody who would take it."""


class CaseNextStepMissingError(DomainError, code="case_next_step_missing"):
    pass


class CaseNextStepInThePastError(DomainError, code="case_next_step_in_the_past"):
    pass


class CaseOwnerWithoutAccessError(DomainError, code="case_owner_without_access"):
    """This person would not see the case."""


class CaseCustomerOfOtherLineError(DomainError, code="case_customer_of_other_line"):
    """People of the line of this case would not see the customer."""


class CaseCustomerHiddenError(DomainError, code="case_customer_hidden"):
    """The case has a customer that this person does not see, so they cannot change it."""


class CaseTextTooLongError(DomainError, code="case_text_too_long"):
    pass


class ProcessMissingError(DomainError, code="case_process_missing"):
    """Nobody has said what stages this kind of cases has in this line."""


class InvalidCaseValueError(DomainError, code="case_invalid_value"):
    """Below zero, or in another currency."""


class AnswerNotMissedError(DomainError, code="case_answer_not_missed"):
    """There is still time, somebody has answered, or another worker was first."""


class ReportedTooLongAgoError(DomainError, code="case_reported_too_long_ago"):
    """More likely a mistyped year than a customer who has waited for so long."""


class ReportedInTheFutureError(DomainError, code="case_reported_in_the_future"):
    pass


class CaseChangedError(DomainError, code="case_changed"):
    """Somebody has saved it in the meantime."""


class CaseUnchangedError(DomainError, code="case_unchanged"):
    pass


class CaseClosedError(DomainError, code="case_closed"):
    pass


class CaseOpenError(DomainError, code="case_open"):
    pass


class CaseNotTakenError(DomainError, code="case_not_taken"):
    """Nobody has said "Biorę" yet."""


class CaseTakenError(DomainError, code="case_taken"):
    """Carries `owner`: the name of the person who was first."""


class StageOfOtherProcessError(DomainError, code="case_stage_of_other_process"):
    pass


class GateClosedError(DomainError, code="case_gate_closed"):
    """Carries `missing`: the rules and what to do about each of them."""


class CaseAnsweredError(DomainError, code="case_answered"):
    """Only the first answer counts."""


class InvalidAnswerTimeError(DomainError, code="case_invalid_answer_time"):
    """Before the customer has asked, or later than now."""


class InvalidOutcomeReasonError(DomainError, code="case_invalid_reason"):
    """Not on the list, no longer used, or meant for another outcome."""


class TooManySavedViewsError(DomainError, code="too_many_saved_views"):
    """They would no longer fit above the list."""
