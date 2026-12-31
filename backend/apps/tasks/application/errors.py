from core.domain.errors import DomainError


class TextMissingError(DomainError, code="task_text_missing"):
    """A task, a promise or a comment that says nothing."""


class TextTooLongError(DomainError, code="task_text_too_long"):
    pass


class TooManyMentionedError(DomainError, code="comment_too_many_mentioned"):
    pass


class UnknownContactError(DomainError, code="promise_unknown_contact"):
    """Not a person of this customer. The same answer whether they exist or not."""


class DeadlineTooFarError(DomainError, code="task_deadline_too_far"):
    """More likely a mistyped year than a plan."""


class DeadlineInThePastError(DomainError, code="task_deadline_in_the_past"):
    pass


class PersonWithoutAccessError(DomainError, code="task_person_without_access"):
    """They would not see what the task is about."""


class UnknownSubjectError(DomainError, code="task_unknown_subject"):
    """Tasks do not belong to records of this kind."""


class TaskDoneError(DomainError, code="task_done"):
    pass


class TaskChangedError(DomainError, code="task_changed"):
    """Somebody has saved it in the meantime."""


class TaskUnchangedError(DomainError, code="task_unchanged"):
    pass


class TaskNotNewError(DomainError, code="task_not_new"):
    """Somebody has already worked with it, so it is not a slip any more."""


class PromiseKeptError(DomainError, code="promise_kept"):
    pass


class NobodyToRemindError(RuntimeError):
    """No active owner of the system; without one nobody can work in it at all."""
