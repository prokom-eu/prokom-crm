from core.api.problems import ProblemType, register_problem
from core.feedback.application.commands import TooMuchFeedbackError


def register_problems() -> None:
    register_problem(
        TooMuchFeedbackError,
        ProblemType(429, "Za dużo uwag naraz. Spróbuj ponownie później.", ["retry_after"]),
    )
