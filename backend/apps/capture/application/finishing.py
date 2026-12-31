"""What a draft becomes. The other apps do it with their own actions, rights and events."""

from dataclasses import replace
from uuid import UUID

from apps.capture.application.dto import AsCase, AsCustomer, AsTask
from apps.capture.application.errors import ResultTurnedOffError, TwoCustomersError
from apps.capture.models import Draft
from apps.cases.application.commands import create_case
from apps.customers.application.commands import create_customer
from apps.tasks.application.commands import add_task
from core.actions.application.context import Context
from core.domain.ids import ObjectRef
from core.modules.application.queries import is_on


def make(ctx: Context, draft: Draft, into: AsCustomer | AsCase | AsTask) -> ObjectRef:
    match into:
        case AsCustomer():
            return ObjectRef("customer", _customer(ctx, into))
        case AsCase():
            return ObjectRef("case", _case(ctx, draft, into))
        case AsTask():
            _require_on(ctx, "tasks")
            return ObjectRef("task", add_task(ctx, task=into.task, about=into.about))


def _customer(ctx: Context, new: AsCustomer) -> UUID:
    _require_on(ctx, "customers")
    owner_id = new.owner_id or ctx.require_person().pk
    return create_customer(ctx, card=new.card, owner_id=owner_id, person=new.person)


def _case(ctx: Context, draft: Draft, new: AsCase) -> UUID:
    _require_on(ctx, "cases")
    case = new.case
    if new.new_customer:
        if case.customer_id:
            raise TwoCustomersError
        case = replace(case, customer_id=_customer(ctx, new.new_customer))
    return create_case(
        ctx,
        line=new.line,
        kind=new.kind,
        case=case,
        owner_id=new.owner_id,
        next_step=new.next_step,
        # why: the customer waits since the note was written, not since somebody has finished it.
        reported_at=draft.captured_at,
    )


def _require_on(ctx: Context, module: str) -> None:
    # why: the addresses of a module that is off answer 404, and a draft is not a way around it.
    if not is_on(module, ctx.require_person()):
        raise ResultTurnedOffError
