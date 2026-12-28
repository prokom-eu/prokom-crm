from django.apps import AppConfig


class CoreFeedbackConfig(AppConfig):
    name = "core.feedback"
    label = "core_feedback"
    verbose_name = "Uwagi"

    def ready(self) -> None:
        from core.events.registry import event_types  # noqa: PLC0415 why: Django convention
        from core.feedback.api.problems import register_problems  # noqa: PLC0415 why: as above
        from core.feedback.application.events import FEEDBACK_SENT  # noqa: PLC0415 why: as above
        from core.feedback.permissions import SEND  # noqa: PLC0415 why: as above
        from core.permissions.registry import registry  # noqa: PLC0415 why: as above

        registry.register(SEND)
        event_types.register(FEEDBACK_SENT)
        register_problems()
