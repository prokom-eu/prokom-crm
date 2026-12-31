"""Sentences of the bar that end as a task (docs/22 §3)."""

from apps.tasks.permissions import MODULE, TASKS_EDIT, TASKS_VIEW
from core.command.domain.sentence import Need, Usual, Verb
from core.command.registry import BarCommand

COMMANDS = (
    BarCommand(
        verb=Verb(
            kind="reminder",
            starts=("przypomnij", "przypomnij mi", "przypomnienie"),
            needs=(Need.TEXT, Need.TIME),
        ),
        module=MODULE.code,
        permission=TASKS_EDIT,
    ),
    BarCommand(
        verb=Verb(
            kind="task",
            starts=("zadanie", "dodaj zadanie", "nowe zadanie"),
            for_somebody=True,
            needs=(Need.TEXT, Need.TIME),
            usual=Usual.CLOSING,
        ),
        module=MODULE.code,
        permission=TASKS_EDIT,
        somebody_with=TASKS_VIEW,
    ),
)
