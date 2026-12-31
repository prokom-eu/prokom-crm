"""How a proposal of `cases.create` turns into its inputs, and what the person reads about it."""

from uuid import UUID

from apps.cases.application.commands import create_case
from apps.cases.application.dto import (  # type: ignore[attr-defined]  # why: two of them are
    # not public names of `cases` yet, and this step does not change that app (docs/16, S116).
    CaseData,
    CaseKind,
    CaseSource,
)
from apps.cases.application.queries import processes
from apps.customers.application.work import named_customers
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.permissions.application.access import AccessDeniedError
from core.proposals.registry import Content, Inputs, InvalidProposalError, Proposable

_FIELDS = {"line", "kind", "title", "description", "customer_id", "source"}
_KINDS = {
    CaseKind.SALE: "sprzedaż",
    CaseKind.REQUEST: "zgłoszenie",
    CaseKind.TENDER: "przetarg",
    CaseKind.COMPLAINT: "reklamacja",
}

_NO_STAGES = (
    "Najpierw popraw rodzaj albo linię: te nie mają jeszcze etapów, więc sprawa nie powstanie."
)


def _read(content: Content) -> Inputs:
    # why: also the types, because corrections come from a screen as any JSON.
    if content.keys() != _FIELDS or not all(isinstance(one, str) for one in content.values()):
        raise InvalidProposalError
    customer = content["customer_id"]
    try:
        case = CaseData(
            title=content["title"],
            description=content["description"],
            customer_id=UUID(customer) if customer else None,
            source=CaseSource(content["source"]),
        )
        line, kind = BusinessLine(content["line"]), CaseKind(content["kind"])
    except ValueError:
        # why: the text of a ValueError repeats the wrong value.
        raise InvalidProposalError from None
    return {"line": line, "kind": kind, "case": case}


def _preview(user: StaffUser, inputs: Inputs) -> str:
    case, kind = inputs["case"], inputs["kind"]
    assert isinstance(case, CaseData)  # noqa: S101 why: `_read` has just made it
    assert isinstance(kind, CaseKind)  # noqa: S101 why: as above
    customer = _customer(user, case.customer_id)
    says = (
        f"Powstanie sprawa do wzięcia: {_KINDS[kind]}, linia {inputs['line']}, {customer}, "
        f"„{case.title}”.\nOpis: {case.description}"
    )
    # why: everything that will be saved is shown, or a hidden order could wait at the end.
    return says if _has_stages(user, inputs) else f"{_NO_STAGES}\n{says}"


def _has_stages(user: StaffUser, inputs: Inputs) -> bool:
    try:
        known = processes(user)
    except AccessDeniedError:
        # why: somebody who only adds cases learns it when they accept.
        return True
    return any((one.line, one.kind) == (inputs["line"], inputs["kind"]) for one in known)


def _customer(user: StaffUser, customer_id: UUID | None) -> str:
    seen = named_customers(user, [customer_id]) if customer_id else {}
    return f"klient {seen[customer_id].name}" if customer_id in seen else "bez karty klienta"


NEW_CASE = Proposable(action=create_case.info.name, module="cases", read=_read, preview=_preview)
