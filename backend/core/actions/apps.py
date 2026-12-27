from django.apps import AppConfig
from django.utils.module_loading import autodiscover_modules


class CoreActionsConfig(AppConfig):
    name = "core.actions"
    label = "core_actions"
    verbose_name = "Czynności"

    def ready(self) -> None:
        from core.actions.api.problems import register_problems  # noqa: PLC0415 why: Django convention

        register_problems()
        # why: the list of actions is complete from the start, not only after somebody uses them.
        autodiscover_modules("application.commands")
