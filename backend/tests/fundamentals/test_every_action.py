"""Fundaments 1, 3 and 7 (docs/05 §10) and the ban on machines, on every action of the system.

A new action without an example here stops CI. Made-up actions show that the checks work.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal
from uuid import UUID

import pytest

from apps.ai_gateway.application.commands import begin_call
from apps.ai_gateway.application.ports import Usage
from apps.ai_gateway.models import AiCall
from apps.ai_gateway.permissions import MODULE as AI
from apps.bridge.models import Batch, BridgeClient, StagedRecord, TokenRefusal
from apps.bridge.tests.builders import batch, computer
from apps.capture.application.dto import DraftData
from apps.capture.models import Draft
from apps.capture.permissions import MODULE as CAPTURE
from apps.capture.tests.builders import (
    AS_CUSTOMER,
    CAMERAS,
    draft_of,
    finished_as_task,
    forgotten_until_now,
)
from apps.cases.domain.progress import CaseKind, CaseState, Outcome
from apps.cases.models import Case
from apps.cases.permissions import MODULE as CASES
from apps.cases.tests import builders as cases
from apps.catalog.application.dto import ImportedProduct, ItemData, ProductData, ServiceData
from apps.catalog.models import Bundle, Product, PurchasePrice, ServiceItem, ServiceRate
from apps.catalog.tests import builders as catalog
from apps.customers.application.dto import AddressData, PersonData
from apps.customers.domain.cards import AddressKind, CustomerState
from apps.customers.models import Address, Consent, Contact, Customer, CustomerMerge
from apps.customers.models import DuplicateCandidate as Pair
from apps.customers.tests import builders as customers
from apps.offers.application.commands import set_deputy
from apps.offers.domain.approval import WithoutReason
from apps.offers.domain.states import OfferKind
from apps.offers.models import (
    Approval,
    ApprovalDelegate,
    Offer,
    OfferComment,
    OfferLine,
    OfferLink,
    OfferMail,
    OfferMember,
    OfferPdf,
    OfferVariant,
    OfferVersion,
    UnapprovedSend,
)
from apps.offers.permissions import MODULE as OFFERS
from apps.offers.tests import builders as offers
from apps.tasks.application.dto import PromiseData, TaskData, about_case
from apps.tasks.models import Comment, Promise, Task
from apps.tasks.tests import builders as tasks
from core.actions.application.context import Context, HumanOnlyError
from core.actions.registry import Action, ActionInfo, registry
from core.actions.tests.example import CATALOGUE, codes, register_example
from core.auth.application.session_time import IDLE_MINUTES
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, NOW, staff
from core.domain.ids import ObjectRef, new_id
from core.domain.lines import BusinessLine
from core.events.domain.actor import Actor
from core.events.models import Event
from core.events.registry import event_types
from core.feedback.models import Feedback
from core.files.application.commands import Content
from core.files.models import StoredFile
from core.files.tests.builders import OWNER_KIND, customer_of, register_file_owner
from core.modules.models import ModuleSwitch
from core.modules.registry import modules
from core.modules.tests.builders import turn
from core.permissions.application.access import AccessDeniedError
from core.permissions.registry import registry as permissions
from core.permissions.roles import Role
from core.proposals.models import Proposal
from core.proposals.tests import builders as proposals
from core.settings.models import Setting
from tests.goods import TODAY
from tests.work import why_won

pytestmark = pytest.mark.django_db
MONTAGE = ServiceData(name="Montaż kamery", unit="punkt")


@dataclass(frozen=True)
class Example:
    """How to try an action: it has to add one record and its events."""

    # May first create what the action needs, also with other actions.
    inputs: Callable[[], dict[str, object]]
    count_records: Callable[[], int]
    # More than one only when the action calls others: each of them leaves its own.
    events: int = 1


def _new_case() -> dict[str, object]:
    cases.start_data()
    return {"line": BusinessLine.BUSINESS, "kind": CaseKind.SALE, "case": cases.ASKED}


def _question() -> dict[str, object]:
    turn("ai_gateway", on=True)
    return {
        "purpose": "mail.read",
        "sources": ["mail:example"],
        "model": "fake",
        "worst_cost": Decimal("0.05"),
    }


def _started_call() -> UUID:
    return begin_call(customers.as_(customers.boss()), **_question())  # type: ignore[arg-type]  # why: inputs of any action are `object` here


def _waiting_offer() -> dict[str, object]:
    return {"offer_id": offers.waiting().pk, "version": 3}


def _offer_without_owner() -> dict[str, object]:
    sender = staff("bez-szefa@example.test", role=Role.OWNER)
    return {"offer_id": offers.without_owner(sender=sender).pk, "number": 1}


def _late_offer() -> dict[str, object]:
    known = offers.waiting()
    Offer.objects.filter(pk=known.pk).update(answer_due_at=NOW)
    return {"offer_id": known.pk}


def _line_of_an_offer() -> dict[str, object]:
    known = offers.written()
    line_id, line_version = offers.line_seen(known)
    return {"offer_id": known.pk, "line_id": line_id, "line_version": line_version}


def _changed_line() -> dict[str, object]:
    known = _line_of_an_offer()
    line = offers.typed("Inna kamera", id=known.pop("line_id"))
    return {**known, "line": line}


def _place_for_a_line() -> dict[str, object]:
    known = offers.written()
    variant = OfferVariant.objects.get(version__offer=known)
    return {"offer_id": known.pk, "variant_id": variant.pk, "line": offers.typed()}


def _unsent_offer() -> dict[str, object]:
    known = offers.approved()
    Approval.objects.update(decided_at=NOW - timedelta(days=1))
    return {"offer_id": known.pk}


def _ending_offer() -> dict[str, object]:
    return {"offer_id": offers.ending().pk}


def _new_deputy() -> dict[str, object]:
    return {"person_id": staff("zastepca@example.test").pk, "last_day": TODAY}


def _deputy_to_end() -> dict[str, object]:
    person_id = staff("zastepca@example.test").pk
    boss = customers.as_(customers.boss())
    return {"deputy_id": set_deputy(boss, person_id=person_id, last_day=TODAY)}


def _mail_with_its_file() -> dict[str, object]:
    mail = offers.mail_waiting()
    return {"offer_id": mail.version.offer_id, "mail_id": mail.pk}


def _offer_without_a_link() -> dict[str, object]:
    """Sent before there were links."""
    known = offers.sent()
    OfferLink.objects.all().delete()
    return {"offer_id": known.pk, "number": 1}


def _sent_offer() -> dict[str, object]:
    return {"offer_id": offers.sent().pk, "version": 3}


EXAMPLES = {
    "ai_gateway.begin_call": Example(_question, AiCall.objects.count),
    "ai_gateway.finish_call": Example(
        lambda: {"call_id": _started_call(), "usage": Usage(10, 5, Decimal("0.01"))},
        AiCall.objects.filter(state="ANSWERED").count,
    ),
    "bridge.accept_batch": Example(
        lambda: {"client_id": computer().pk, "batch": batch(), "program_version": "0.1.0"},
        StagedRecord.objects.count,
    ),
    "bridge.add_client": Example(lambda: {"name": "Serwer w biurze"}, BridgeClient.objects.count),
    "bridge.issue_token": Example(
        lambda: {"client_id": computer(token=None).pk, "token_digest": "ab" * 32},
        BridgeClient.objects.filter(token_digest__isnull=False).count,
    ),
    "bridge.note_refused_token": Example(lambda: {"client_id": None}, TokenRefusal.objects.count),
    "bridge.refuse_batch": Example(
        lambda: {
            "client_id": computer().pk,
            "label": batch().label,
            "size": 1,
            "program_version": "0.1.0",
            "problem": "unknown_batch_format",
        },
        Batch.objects.count,
    ),
    "bridge.withdraw_token": Example(
        lambda: {"client_id": computer().pk},
        BridgeClient.objects.filter(token_withdrawn_at__isnull=False).count,
    ),
    "catalog.add_bundle": Example(
        lambda: {"name": "Zestaw", "items": [ItemData(product_id=catalog.product().pk)]},
        Bundle.objects.count,
    ),
    "catalog.add_product": Example(
        lambda: {"product": ProductData(name="Router")}, Product.objects.count
    ),
    "catalog.add_purchase_price": Example(
        lambda: {"product_id": catalog.product().pk, "price": catalog.price()},
        PurchasePrice.objects.count,
    ),
    "catalog.add_service": Example(
        lambda: {"service": MONTAGE, "rate": catalog.rate()}, ServiceItem.objects.count
    ),
    "catalog.change_bundle": Example(
        lambda: {
            "bundle_id": catalog.bundle().pk,
            "version": 1,
            "name": "Zmieniony",
            "items": [ItemData(product_id=catalog.product().pk)],
        },
        Bundle.objects.filter(version=2).count,
    ),
    "catalog.change_product": Example(
        lambda: {
            "product_id": catalog.product().pk,
            "version": 1,
            "product": ProductData(name="Zmieniony"),
        },
        Product.objects.filter(version=2).count,
    ),
    "catalog.change_service": Example(
        lambda: {"service_id": catalog.service().pk, "version": 1, "service": MONTAGE},
        ServiceItem.objects.filter(version=2).count,
    ),
    "catalog.import": Example(
        lambda: {"products": [ImportedProduct(key="101", name="Router")]}, Product.objects.count
    ),
    "catalog.set_rate": Example(
        lambda: {
            "service_id": catalog.service().pk,
            "rate": catalog.rate(),
            "valid_from": catalog.TODAY,
        },
        ServiceRate.objects.count,
    ),
    "capture.change": Example(
        lambda: {
            "draft_id": draft_of(customers.boss()).pk,
            "version": 1,
            "draft": DraftData(text="Dwie kamery"),
        },
        Draft.objects.filter(version=2).count,
    ),
    "capture.finish": Example(
        lambda: {"draft_id": draft_of(customers.boss()).pk, "version": 1, "into": AS_CUSTOMER},
        Customer.objects.count,
        events=2,
    ),
    "capture.hand_over": Example(
        lambda: {
            "draft_id": draft_of(customers.boss()).pk,
            "holder_id": customers.seller(email="nowa@example.test").pk,
        },
        Draft.objects.filter(holder__email="nowa@example.test").count,
    ),
    "capture.reject": Example(
        lambda: {"draft_id": draft_of(customers.boss()).pk, "version": 1, "reason": "Pomyłka"},
        Draft.objects.exclude(reason="").count,
    ),
    "capture.remind": Example(
        lambda: {"draft_id": forgotten_until_now(customers.boss()).pk},
        Draft.objects.filter(remind_at=None).count,
    ),
    "capture.reopen": Example(
        lambda: {"draft_id": finished_as_task(customers.boss()).pk},
        Draft.objects.filter(state="OPEN").count,
    ),
    "capture.save": Example(lambda: {"draft": CAMERAS}, Draft.objects.count),
    "cases.assign": Example(
        lambda: {
            "case_id": cases.led_by(customers.seller(email="ola@example.test")).pk,
            "owner_id": customers.seller(email="nowa@example.test").pk,
        },
        Case.objects.filter(owner__email="nowa@example.test").count,
    ),
    "cases.change_stage": Example(
        lambda: {
            "case_id": cases.led_by(customers.seller(email="ola@example.test")).pk,
            "version": 1,
            "stage_id": cases.stage("kwalifikacja").pk,
        },
        Case.objects.filter(stage__name="kwalifikacja").count,
    ),
    "cases.close": Example(
        lambda: {
            "case_id": cases.led_by(customers.seller(email="ola@example.test")).pk,
            "version": 1,
            "outcome": Outcome.WON,
            "reason_id": cases.reason(Outcome.WON).pk,
        },
        Case.objects.filter(state=CaseState.WON).count,
    ),
    "cases.create": Example(_new_case, Case.objects.count),
    "cases.edit": Example(
        lambda: {
            "case_id": cases.new_case().pk,
            "version": 1,
            "case": replace(cases.ASKED, title="Zmieniona"),
        },
        Case.objects.filter(title="Zmieniona").count,
    ),
    "cases.miss_answer": Example(
        lambda: {"case_id": cases.forgotten().pk},
        Case.objects.filter(answer_missed_at__isnull=False).count,
    ),
    "cases.note_answer": Example(
        lambda: {"case_id": cases.led_by(customers.seller(email="ola@example.test")).pk},
        Case.objects.filter(answered_at__isnull=False).count,
    ),
    "cases.reopen": Example(
        lambda: {
            "case_id": cases.closed(customers.seller(email="ola@example.test")).pk,
            "version": 2,
            "next_step": cases.CALL,
        },
        Case.objects.filter(state=CaseState.OPEN).count,
    ),
    "cases.set_next_step": Example(
        lambda: {
            "case_id": cases.led_by(customers.seller(email="ola@example.test")).pk,
            "version": 1,
            "next_step": replace(cases.CALL, text="Wyślij ofertę"),
        },
        Case.objects.filter(next_step="Wyślij ofertę").count,
    ),
    "cases.take": Example(
        lambda: {"case_id": cases.new_case().pk},
        Case.objects.filter(owner__isnull=False).count,
    ),
    "customers.add_address": Example(
        lambda: {
            "customer_id": customers.customer().pk,
            "address": AddressData(kind=AddressKind.DELIVERY, city="Rabka-Zdrój"),
        },
        Address.objects.count,
    ),
    "customers.add_person": Example(
        lambda: {"customer_id": customers.customer().pk, "person": customers.ANNA},
        Contact.objects.count,
    ),
    "customers.archive": Example(
        lambda: {"customer_id": customers.customer().pk},
        Customer.objects.filter(state=CustomerState.ARCHIVED).count,
    ),
    "customers.note_call": Example(
        lambda: {"customer_id": customers.customer().pk},
        Event.objects.filter(type="customer.called").count,
    ),
    "customers.assign": Example(
        lambda: {
            "customer_id": customers.customer().pk,
            "owner_id": customers.seller(email="nowa@example.test").pk,
        },
        Customer.objects.filter(owner__email="nowa@example.test").count,
    ),
    "customers.change_address": Example(
        lambda: {
            "address_id": (known := customers.address_of(customers.customer())).pk,
            "customer_id": known.customer_id,
            "version": 1,
            "address": AddressData(kind=AddressKind.DELIVERY, city="Zakopane"),
        },
        Address.objects.filter(city="Zakopane").count,
    ),
    "customers.change_person": Example(
        lambda: {
            **customers.on_screen(customers.customer(person=customers.ANNA).contacts.get()),
            "person": PersonData(first_name="Maria"),
        },
        Contact.objects.filter(first_name="Maria").count,
    ),
    "customers.create": Example(
        lambda: {"card": customers.card(), "owner_id": customers.boss().pk},
        Customer.objects.count,
    ),
    "customers.dismiss_duplicate": Example(
        lambda: {"pair_id": customers.duplicates().pk}, Pair.objects.exclude(decision="").count
    ),
    "customers.edit": Example(
        lambda: {
            "customer_id": customers.customer().pk,
            "version": 1,
            "card": customers.card("Nowa nazwa"),
        },
        Customer.objects.filter(name="Nowa nazwa").count,
    ),
    "customers.give_consent": Example(
        lambda: {
            "contact_id": customers.customer(person=customers.ANNA).contacts.get().pk,
            "consent": customers.YES,
        },
        Consent.objects.count,
    ),
    "customers.merge": Example(
        lambda: {
            "source_id": customers.customer("Watra").pk,
            "target_id": customers.customer("Karczma Watra").pk,
        },
        CustomerMerge.objects.count,
    ),
    "customers.remove_address": Example(
        lambda: {
            "address_id": (known := customers.address_of(customers.customer())).pk,
            "customer_id": known.customer_id,
            "version": 1,
        },
        lambda: int(Customer.objects.exists() and not Address.objects.exists()),
    ),
    "customers.undo_merge": Example(
        lambda: {"merge_id": customers.merged().pk},
        CustomerMerge.objects.filter(undone_at__isnull=False).count,
    ),
    "customers.withdraw_consent": Example(
        lambda: {"consent_id": customers.consented().pk},
        Consent.objects.filter(withdrawn_at__isnull=False).count,
    ),
    "example.add": Example(lambda: {"name": "a"}, lambda: len(codes())),
    "example.send": Example(lambda: {"name": "a"}, lambda: len(codes())),
    "feedback.send": Example(
        lambda: {"screen": "/klienci", "text": "Za małe litery"}, Feedback.objects.count
    ),
    "files.add": Example(
        lambda: {
            "owner": ObjectRef(OWNER_KIND, customer_of(staff("klient@example.test")).pk),
            "name": "umowa.pdf",
            "content": Content(sha256="ab" * 32, size=1, media_type="application/pdf"),
        },
        StoredFile.objects.count,
    ),
    "modules.switch": Example(
        lambda: {"module": "customers", "enabled": False}, ModuleSwitch.objects.count
    ),
    "offers.create": Example(
        lambda: {"case_id": cases.new_case().pk, "kind": OfferKind.FULL}, Offer.objects.count
    ),
    "offers.ask_approval": Example(
        lambda: {"offer_id": offers.written().pk, "version": 2}, Approval.objects.count
    ),
    "offers.withdraw_approval": Example(
        _waiting_offer, Approval.objects.filter(decision="WITHDRAWN").count
    ),
    "offers.approve": Example(_waiting_offer, Offer.objects.filter(state="APPROVED").count),
    "offers.approve_and_send": Example(_waiting_offer, Offer.objects.filter(state="SENT").count),
    "offers.return": Example(
        lambda: {**_waiting_offer(), "note": "Popraw cenę"},
        Approval.objects.filter(decision="RETURNED").count,
    ),
    "offers.send_unapproved": Example(
        lambda: {**_waiting_offer(), "reason": WithoutReason.NO_ANSWER},
        UnapprovedSend.objects.count,
    ),
    "offers.note_unapproved_seen": Example(
        _offer_without_owner, UnapprovedSend.objects.filter(seen_at__isnull=False).count
    ),
    "offers.note_opening": Example(
        lambda: {"offer_id": offers.waiting().pk},
        Approval.objects.filter(opened_at__isnull=False).count,
    ),
    "offers.set_answer_due": Example(
        lambda: {"offer_id": offers.offer().pk, "answer_due_at": NOW + timedelta(hours=1)},
        Offer.objects.filter(answer_due_is_exact=True).count,
    ),
    "offers.remind_decision": Example(
        _late_offer, Approval.objects.filter(told_step="OVERDUE").count
    ),
    "offers.save_line": Example(_changed_line, OfferLine.objects.filter(name="Inna kamera").count),
    "offers.add_line": Example(_place_for_a_line, OfferLine.objects.count),
    "offers.remove_line": Example(_line_of_an_offer, lambda: -OfferLine.objects.count()),
    "offers.take": Example(
        lambda: {"offer_id": offers.free_offer().pk}, OfferMember.objects.filter(part="LEAD").count
    ),
    "offers.join": Example(
        lambda: {"offer_id": offers.free_offer().pk}, OfferMember.objects.filter(part="HELP").count
    ),
    "offers.hand_over": Example(
        lambda: {
            "offer_id": offers.offer().pk,
            "person_id": customers.seller(email="prowadzi@example.test").pk,
        },
        OfferMember.objects.filter(part="HELP").count,
    ),
    "offers.comment": Example(
        lambda: {"offer_id": offers.offer().pk, "text": "Zapytać o montaż"},
        OfferComment.objects.count,
    ),
    "offers.remind_sending": Example(
        _unsent_offer, Approval.objects.filter(unsent_told_at__isnull=False).count
    ),
    "offers.remind_ending": Example(
        _ending_offer, Offer.objects.filter(ending_told_for__isnull=False).count
    ),
    "offers.set_deputy": Example(_new_deputy, ApprovalDelegate.objects.count),
    "offers.end_deputy": Example(
        _deputy_to_end, ApprovalDelegate.objects.filter(ended_at__isnull=False).count
    ),
    "offers.accept": Example(
        lambda: {**_sent_offer(), "reason_id": why_won()},
        Offer.objects.filter(state="ACCEPTED").count,
        events=2,
    ),
    "offers.copy": Example(
        lambda: {"offer_id": offers.sent().pk, "case_id": cases.new_case().pk},
        Offer.objects.count,
    ),
    "offers.expire": Example(
        lambda: {"offer_id": offers.outdated().pk}, Offer.objects.filter(state="EXPIRED").count
    ),
    "offers.make_link": Example(_offer_without_a_link, OfferLink.objects.count),
    "offers.send_mail": Example(
        lambda: {"offer_id": offers.sent().pk, "number": 1, "mail": offers.letter()},
        OfferMail.objects.count,
    ),
    "offers.deliver_mail": Example(
        _mail_with_its_file, OfferMail.objects.filter(went_out_at__isnull=False).count
    ),
    "offers.give_up_mail": Example(
        lambda: {**_mail_with_its_file(), "why": "LATE"},
        OfferMail.objects.filter(failed_at__isnull=False).count,
    ),
    "offers.keep_pdf": Example(
        lambda: {"offer_id": offers.sent().pk, "number": 1}, OfferPdf.objects.count
    ),
    "offers.mark_sent": Example(
        lambda: {"offer_id": offers.written().pk, "version": 2},
        Offer.objects.filter(state="SENT").count,
    ),
    "offers.reject": Example(_sent_offer, Offer.objects.filter(state="REJECTED").count),
    "offers.start_version": Example(_sent_offer, OfferVersion.objects.count),
    "offers.edit_version": Example(
        lambda: {
            "offer_id": offers.offer().pk,
            "version": 1,
            "content": offers.saying(offers.typed()),
        },
        OfferLine.objects.count,
    ),
    "comments.add": Example(
        lambda: {"case_id": cases.new_case().pk, "text": "Klient woli środę"},
        Comment.objects.count,
    ),
    "promises.give": Example(
        lambda: {
            "promise": PromiseData(
                text="Oddzwonię", promised_by=customers.boss().pk, due_at=tasks.TOMORROW
            ),
            "about": about_case(cases.new_case().pk),
        },
        Promise.objects.count,
    ),
    "promises.keep": Example(
        lambda: {"promise_id": tasks.promise_of(customers.boss(), cases.new_case().pk).pk},
        Promise.objects.filter(kept_at__isnull=False).count,
    ),
    "proposals.accept": Example(
        lambda: {"proposal_id": proposals.proposal_for(customers.boss()).pk, "corrections": {}},
        Proposal.objects.filter(decision="ACCEPTED").count,
        events=2,
    ),
    "proposals.make": Example(
        lambda: {
            "action": proposals.FEEDBACK.action,
            "content": proposals.CONTENT,
            "author": "example.reader",
            "basis": proposals.BASIS,
        },
        Proposal.objects.count,
    ),
    "proposals.reject": Example(
        lambda: {"proposal_id": proposals.proposal_for(customers.boss()).pk},
        Proposal.objects.filter(decision="REJECTED").count,
    ),
    "tasks.add": Example(
        lambda: {
            "task": TaskData(
                title="Zadzwoń", assignee_id=customers.boss().pk, due_at=tasks.TOMORROW
            )
        },
        Task.objects.count,
    ),
    "tasks.change": Example(
        lambda: {
            "task_id": tasks.task_for(customers.boss()).pk,
            "version": 1,
            "task": TaskData(
                title="Inaczej", assignee_id=customers.boss().pk, due_at=tasks.TOMORROW
            ),
        },
        Task.objects.filter(title="Inaczej").count,
    ),
    "tasks.finish": Example(
        lambda: {"task_id": tasks.task_for(customers.boss()).pk},
        Task.objects.filter(done_at__isnull=False).count,
    ),
    "tasks.withdraw": Example(
        # Only whoever has added it may take it back, so `person` finds the same account.
        lambda: {"task_id": tasks.task_for(staff(role=Role.OWNER)).pk},
        Event.objects.filter(type="task.withdrawn").count,
    ),
    "settings.change": Example(
        lambda: {"key": IDLE_MINUTES.key, "value": 30}, Setting.objects.count
    ),
}
ACTIONS = [*registry, *CATALOGUE]


def only(wanted: Callable[[ActionInfo], bool]) -> list[Action]:
    return [action for action in ACTIONS if wanted(action.info)]


@pytest.fixture(autouse=True)
def example(monkeypatch: pytest.MonkeyPatch) -> None:
    register_example(monkeypatch)
    register_file_owner(monkeypatch)
    # why: the examples have replaced the modules. A draft goes only to who has this one, and
    # an offer asks for the name of its case.
    modules.register(CAPTURE)
    modules.register(CASES)
    proposals.register_proposable(monkeypatch)
    # why: the examples above bring made-up modules in place of the real ones.
    modules.register(AI)
    modules.register(OFFERS)


def without_example(actions: Iterable[Action]) -> set[str]:
    return {action.info.name for action in actions} - EXAMPLES.keys()


@dataclass(frozen=True)
class Trial:
    """One action with its input ready, and what it has added since then."""

    action: Action
    inputs: dict[str, object]
    before: tuple[int, int]

    @classmethod
    def of(cls, action: Action) -> Trial:
        inputs = EXAMPLES[action.info.name].inputs()
        return cls(action, inputs, _count(action))

    def run(self, ctx: Context) -> object:
        return self.action(ctx, **self.inputs)

    def added(self) -> tuple[int, int]:
        records, events = _count(self.action)
        return records - self.before[0], events - self.before[1]


def _expected(action: Action) -> tuple[int, int]:
    return 1, EXAMPLES[action.info.name].events


def _count(action: Action) -> tuple[int, int]:
    return EXAMPLES[action.info.name].count_records(), Event.objects.count()


def person(role: Role = Role.OWNER, *, is_active: bool = True) -> Context:
    known = StaffUser.objects.filter(email="anna@example.test")
    known.update(role=role, is_active=is_active)
    user = known.first() or staff(role=role, is_active=is_active)
    return Context.for_person(user, clock=CLOCK, idempotency_key="k1")


def somebody_without(right: str) -> Context:
    allowed = permissions.get(right).roles | {Role.OWNER}
    others = [role for role in Role if role not in allowed]
    # why: a right that every role has is still refused to a disabled account.
    return person(others[0]) if others else person(is_active=False)


def machines(right: str) -> list[Context]:
    owner = staff("szef@example.test", role=Role.OWNER)
    agent = Actor.agent(new_id(), on_behalf_of=owner.pk)
    automation = Actor.automated("example.nightly")
    return [
        Context(actor=agent, user=owner, clock=CLOCK, idempotency_key="k1"),
        Context(actor=automation, granted={right}, clock=CLOCK, idempotency_key="k1"),
    ]


def test_every_action_has_an_example() -> None:
    assert ACTIONS
    assert without_example(ACTIONS) == set()


def test_missing_example_is_noticed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(EXAMPLES, "example.add")

    assert without_example(ACTIONS) == {"example.add"}


@pytest.mark.parametrize("action", ACTIONS, ids=lambda action: action.info.name)
def test_every_action_is_declared_with_a_known_right_and_event(action: Action) -> None:
    assert permissions.get(action.info.permission)
    assert event_types.get(action.info.emits)


@pytest.mark.parametrize("action", ACTIONS, ids=lambda action: action.info.name)
def test_every_action_records_its_event(action: Action) -> None:
    trial = Trial.of(action)
    ctx = person()

    trial.run(ctx)

    event = Event.objects.order_by("id").last()
    assert event
    assert (event.type, event.actor_id) == (action.info.emits, ctx.actor.id)
    assert trial.added() == _expected(action)


@pytest.mark.parametrize("action", ACTIONS, ids=lambda action: action.info.name)
def test_every_action_refuses_without_the_right(action: Action) -> None:
    trial = Trial.of(action)

    with pytest.raises(AccessDeniedError):
        trial.run(somebody_without(action.info.permission))

    assert trial.added() == (0, 0)


@pytest.mark.parametrize(
    "action", only(lambda info: info.idempotent), ids=lambda one: one.info.name
)
def test_every_idempotent_action_acts_once_for_one_key(action: Action) -> None:
    trial = Trial.of(action)
    ctx = person()

    first, second = trial.run(ctx), trial.run(ctx)

    assert first == second
    assert trial.added() == _expected(action)


@pytest.mark.parametrize(
    "action", only(lambda info: info.human_only), ids=lambda one: one.info.name
)
def test_every_action_for_people_refuses_machines(action: Action) -> None:
    trial = Trial.of(action)

    for ctx in machines(action.info.permission):
        with pytest.raises(HumanOnlyError):
            trial.run(ctx)

    assert trial.added() == (0, 0)
