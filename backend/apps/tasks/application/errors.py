from core.domain.errors import DomainError


class TextMissingError(DomainError, code="task_text_missing"):
    """A task, a promise or a comment that says nothing."""


class TextTooLongError(DomainError, code="task_text_too_long"):
    pass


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


class PromiseKeptError(DomainError, code="promise_kept"):
    pass
