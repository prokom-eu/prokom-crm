from core.domain.errors import DomainError


class AiOffError(DomainError, code="ai_off"):
    """No provider in the settings, or the module is turned off. The rest of the system works."""


class AiLimitReachedError(DomainError, code="ai_limit_reached"):
    """This question could cost more than what is left for the month."""


class AiMayNotSeeError(DomainError, code="ai_may_not_see"):
    """The text is more secret than what may leave the company, or nobody has said how secret."""


class AiTextTooLongError(DomainError, code="ai_text_too_long"):
    """Refused, not cut: half of a mail may say something else than the whole."""


class AiAlreadyAskedError(DomainError, code="ai_already_asked"):
    """The same click came twice; the first one has the answer."""


class AiAnswerError(DomainError, code="ai_answer_invalid"):
    """The answer does not fit the form. Raise it `from None`: the cause may quote the mail."""
