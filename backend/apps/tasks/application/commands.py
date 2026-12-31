from collections.abc import Collection
from datetime import timedelta
from uuid import UUID

from apps.tasks.application.dto import PromiseData, TaskData, about_case
from apps.tasks.application.errors import (
    PromiseKeptError,
    TaskChangedError,
    TaskDoneError,
    TaskNotNewError,
    TaskUnchangedError,
)
from apps.tasks.application.events import (
    COMMENT_ADDED,
    PROMISE_GIVEN,
    PROMISE_KEPT,
    TASK_ADDED,
    TASK_CHANGED,
    TASK_DONE,
    TASK_WITHDRAWN,
)
from apps.tasks.application.writing import (
    colleagues,
    deadline,
    locked_promise,
    locked_task,
    many_lines,
    one_line,
    origin_of,
    person_for,
    person_of_customer,
    place_of,
)
from apps.tasks.domain.kinds import CommentSource
from apps.tasks.models import Comment, Promise, Task
from apps.tasks.permissions import TASKS_EDIT
from core.actions.application.command import command
from core.actions.application.context import Context, HumanOnlyError
from core.dataclass.classes import DataClass
from core.domain.ids import ObjectRef
from core.events.domain.actor import ActorKind

# "Cofnij" is for a mistake seen at once. Later the person who has the task knows about it.
_TIME_TO_WITHDRAW = timedelta(minutes=10)


@command(
    name="tasks.add",
    description="Dodaje zadanie z wykonawcą i terminem",
    permission=TASKS_EDIT,
    emits=TASK_ADDED.name,
    idempotent=True,
    human_only=False,
)
def add_task(ctx: Context, *, task: TaskData, about: ObjectRef | None = None) -> UUID:
    place = place_of(ctx, about)
    added = Task.objects.create(
        title=one_line(task.title),
        assignee=person_for(place, task.assignee_id),
        due_at=deadline(ctx, task.due_at),
        origin=origin_of(ctx),
        created_by=ctx.user,
        created_at=ctx.clock.now(),
        **place,
    )
    ctx.record(
        TASK_ADDED.name,
        subject=ObjectRef("task", added.pk),
        customer_id=added.customer_id,
        case_id=added.case_id,
        after={
            "assignee_id": str(task.assignee_id),
            "due_at": task.due_at.isoformat(),
            "origin": added.origin,
        },
    )
    return added.pk


@command(
    name="tasks.change",
    description="Zmienia treść, termin albo wykonawcę zadania",
    permission=TASKS_EDIT,
    emits=TASK_CHANGED.name,
    idempotent=False,
    human_only=True,
)
def change_task(ctx: Context, *, task_id: UUID, version: int, task: TaskData) -> None:
    changing = locked_task(ctx, task_id)
    _require_open(changing)
    if changing.version != version:
        raise TaskChangedError
    previous = changing.assignee_id
    wanted = {"title": one_line(task.title), "due_at": task.due_at, "assignee_id": task.assignee_id}
    changed = [name for name, value in wanted.items() if getattr(changing, name) != value]
    if not changed:
        raise TaskUnchangedError
    if "due_at" in changed:
        deadline(ctx, task.due_at)
    if "assignee_id" in changed:
        person_for(changing, task.assignee_id)
    for name in changed:
        setattr(changing, name, wanted[name])
    changing.version += 1
    changing.save()
    moved = "assignee_id" in changed
    ctx.record(
        TASK_CHANGED.name,
        subject=ObjectRef("task", changing.pk),
        customer_id=changing.customer_id,
        case_id=changing.case_id,
        before={"assignee_id": str(previous)} if moved else None,
        after={"assignee_id": str(task.assignee_id)} if moved else None,
        data={"fields": sorted(name.removesuffix("_id") for name in changed)},
    )


@command(
    name="tasks.finish",
    description="Oznacza zadanie jako zrobione",
    permission=TASKS_EDIT,
    emits=TASK_DONE.name,
    idempotent=False,
    human_only=True,
)
def finish_task(ctx: Context, *, task_id: UUID) -> None:
    """Also a task of a colleague: whoever has done it says so."""
    task = locked_task(ctx, task_id)
    _require_open(task)
    task.done_at, task.done_by = ctx.clock.now(), ctx.require_person()
    task.version += 1
    task.save()
    ctx.record(
        TASK_DONE.name,
        subject=ObjectRef("task", task.pk),
        customer_id=task.customer_id,
        case_id=task.case_id,
    )


@command(
    name="tasks.withdraw",
    description="Cofa zadanie dodane przez pomyłkę",
    permission=TASKS_EDIT,
    emits=TASK_WITHDRAWN.name,
    idempotent=False,
    human_only=True,
)
def withdraw_task(ctx: Context, *, task_id: UUID) -> None:
    """Only by whoever has just added it and before anybody touches it. The log keeps both."""
    task = locked_task(ctx, task_id)
    is_mine = task.created_by_id == ctx.require_person().pk
    is_fresh = ctx.clock.now() - task.created_at <= _TIME_TO_WITHDRAW
    if not (is_mine and is_fresh) or task.version > 1:
        raise TaskNotNewError
    ctx.record(
        TASK_WITHDRAWN.name,
        subject=ObjectRef("task", task.pk),
        before={"assignee_id": str(task.assignee_id), "due_at": task.due_at.isoformat()},
        customer_id=task.customer_id,
        case_id=task.case_id,
    )
    task.delete()


@command(
    name="promises.give",
    description="Zapisuje obietnicę złożoną klientowi",
    permission=TASKS_EDIT,
    emits=PROMISE_GIVEN.name,
    idempotent=True,
    human_only=False,
)
def give_promise(ctx: Context, *, promise: PromiseData, about: ObjectRef) -> UUID:
    if ctx.actor.kind is ActorKind.AGENT:
        # why: a word given to a customer binds a person, so a person gives it.
        raise HumanOnlyError(permission=TASKS_EDIT)
    place = place_of(ctx, about)
    given = Promise.objects.create(
        text=one_line(promise.text),
        promised_by=person_for(place, promise.promised_by),
        created_by=ctx.user,
        contact_id=person_of_customer(place, promise.contact_id),
        due_at=deadline(ctx, promise.due_at),
        origin=origin_of(ctx),
        created_at=ctx.clock.now(),
        **place,
    )
    ctx.record(
        PROMISE_GIVEN.name,
        subject=ObjectRef("promise", given.pk),
        customer_id=given.customer_id,
        case_id=given.case_id,
        after={
            "promised_by": str(promise.promised_by),
            "due_at": promise.due_at.isoformat(),
            "origin": given.origin,
        },
    )
    return given.pk


@command(
    name="promises.keep",
    description="Oznacza obietnicę jako dotrzymaną",
    permission=TASKS_EDIT,
    emits=PROMISE_KEPT.name,
    idempotent=False,
    human_only=True,
)
def keep_promise(ctx: Context, *, promise_id: UUID) -> None:
    promise = locked_promise(ctx, promise_id)
    if promise.kept_at:
        raise PromiseKeptError
    promise.kept_at, promise.kept_by = ctx.clock.now(), ctx.require_person()
    promise.save()
    ctx.record(
        PROMISE_KEPT.name,
        subject=ObjectRef("promise", promise.pk),
        customer_id=promise.customer_id,
        case_id=promise.case_id,
    )


@command(
    name="comments.add",
    description="Dodaje komentarz do sprawy",
    permission=TASKS_EDIT,
    emits=COMMENT_ADDED.name,
    idempotent=True,
    human_only=True,
)
def add_comment(
    ctx: Context, *, case_id: UUID, text: str, mentioned: Collection[UUID] = ()
) -> UUID:
    """A mentioned person who does not see the case gets no message (`reactions.py`)."""
    added = Comment.objects.create(
        author=ctx.require_person(),
        text=many_lines(text),
        source=CommentSource.PANEL,
        mentioned=colleagues(mentioned),
        data_class=DataClass.CONFIDENTIAL,
        created_at=ctx.clock.now(),
        **place_of(ctx, about_case(case_id)),
    )
    ctx.record(
        COMMENT_ADDED.name,
        subject=ObjectRef("comment", added.pk),
        customer_id=added.customer_id,
        case_id=added.case_id,
        data={"mentioned": [str(one) for one in added.mentioned]},
    )
    return added.pk


def _require_open(task: Task) -> None:
    if task.done_at:
        raise TaskDoneError
