"""What the apps register: once, and with rights that exist."""

from dataclasses import replace

import pytest
from django.core.management import call_command
from django.core.management.base import SystemCheckError

from core.command.domain.sentence import Verb
from core.command.domain.when import fold
from core.command.registry import BarCommand, BarCommands, DuplicateCommandError, bar_commands

CALL = BarCommand(
    verb=Verb(kind="call", starts=("zadzwon",)), module="customers", permission="customers.view"
)


def test_command_registers_once() -> None:
    commands = BarCommands()
    commands.register(CALL)
    commands.register(CALL)

    assert list(commands) == [CALL]
    with pytest.raises(DuplicateCommandError):
        commands.register(replace(CALL, module="cases"))


@pytest.mark.parametrize(
    ("wrong", "said"),
    [
        (replace(CALL, permission="customers.veiw"), "customers.veiw"),
        (replace(CALL, somebody_with="nobody.has"), "nobody.has"),
        (replace(CALL, module="custmers"), "custmers"),
    ],
)
def test_mistake_in_a_command_stops_the_start(
    monkeypatch: pytest.MonkeyPatch, wrong: BarCommand, said: str
) -> None:
    monkeypatch.setattr(bar_commands, "_commands", {"call": wrong})

    with pytest.raises(SystemCheckError, match=said):
        call_command("check", tag=["security"])


def test_every_start_is_written_as_the_bar_reads_it() -> None:
    starts = [start for command in bar_commands for start in command.verb.starts]

    assert starts
    assert [fold(start) for start in starts] == starts
