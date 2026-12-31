from collections.abc import Collection, Sequence
from datetime import date
from uuid import UUID

from django.db.models import Prefetch, QuerySet

from apps.cases.application.work import named_cases
from apps.customers.application.work import NamedCustomer, named_customers
from apps.offers.application.content import BuiltVariant, built
from apps.offers.application.deputies import deputies_on, may_approve
from apps.offers.application.dto import (
    ApprovalShown,
    CommentPage,
    CommentShown,
    DeputyDecision,
    DeputyShown,
    MemberShown,
    OfferCard,
    OfferFilters,
    OfferPage,
    OfferRow,
    SentWithoutOwner,
    UnapprovedShown,
    VersionData,
    VersionShown,
)
from apps.offers.application.shown import (
    Seen,
    approval_shown,
    profit_shown,
    sender_of,
    unapproved_shown,
    version_shown,
)
from apps.offers.application.writing import customer_changed, draft_of
from apps.offers.domain.content import Layout
from apps.offers.domain.pricing import Basis
from apps.offers.domain.states import OfferKind, OfferState
from apps.offers.domain.team import Part
from apps.offers.models import (
    Approval,
    Offer,
    OfferLine,
    OfferMember,
    OfferVariant,
    OfferVersion,
    UnapprovedSend,
)
from apps.offers.permissions import OFFERS_APPROVE, OFFERS_EDIT, OFFERS_VIEW, OFFERS_VIEW_COST
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.permissions.application.access import has_permission, require_permission
from core.permissions.application.records import RecordDeniedError, get_visible, visible

PAGE = 100


def offer_list(user: StaffUser, filters: OfferFilters, *, after: UUID | None = None) -> OfferPage:
    """The newest first. `after` is the last one that the person already has on the screen."""
    require_permission(user, OFFERS_VIEW)
    found = _found(visible(user, _with_versions()), filters)
    if after:
        found = found.filter(pk__lt=after)
    # One more than the page says whether there is a next one.
    read = list(found.order_by("-id")[: PAGE + 1])
    return OfferPage(tuple(_rows(user, read[:PAGE])), has_more=len(read) > PAGE)


def offer_row(user: StaffUser, offer_id: UUID) -> OfferRow:
    require_permission(user, OFFERS_VIEW)
    return _rows(user, [get_visible(user, _with_versions(), offer_id)])[0]


def offer_card(user: StaffUser, offer_id: UUID, *, day: date) -> OfferCard:
    """With the newest version. `day` says which costs are already old."""
    row = offer_row(user, offer_id)
    offer = get_visible(user, Offer.objects.all(), offer_id)
    case = row.case
    return OfferCard(
        row,
        version_card(user, offer_id, row.version_number, day=day),
        accepted_variant_id=offer.accepted_variant_id,
        rejected_because=offer.rejected_because,
        customer_changed=case is not None and customer_changed(offer, case.customer_id),
        members=_members(offer),
        approval=_last_question(offer, row.version_number),
        unapproved=_without_owner(offer, row.version_number),
        may_approve=may_approve(user, day),
    )


def version_card(user: StaffUser, offer_id: UUID, number: int, *, day: date) -> VersionShown:
    """Also an older one, exactly as the customer got it."""
    require_permission(user, OFFERS_VIEW)
    offer = get_visible(user, Offer.objects.all(), offer_id)
    in_order = Prefetch("lines", OfferLine.objects.order_by("position"))
    variants = OfferVariant.objects.order_by("position").prefetch_related(in_order)
    versions = offer.versions.select_related("issuer", "sent_by")
    version = versions.prefetch_related(Prefetch("variants", variants)).filter(number=number)
    if (found := version.first()) is None:
        raise RecordDeniedError
    return version_shown(
        found,
        [BuiltVariant(one, tuple(one.lines.all())) for one in found.variants.all()],
        customer=_customer(user, found.customer_id if found.sent_at else offer.customer_id),
        day=day,
        seen=_seen(user, offer, found, day),
    )


def preview(user: StaffUser, offer_id: UUID, content: VersionData, *, day: date) -> VersionShown:
    """What saving would give. The screen never counts anything itself."""
    require_permission(user, OFFERS_EDIT)
    offer = get_visible(user, Offer.objects.all(), offer_id)
    draft = draft_of(offer, user, day)
    variants = built(user, draft, content, line=BusinessLine(offer.line), day=day)
    seen = Seen.COSTS if has_permission(user, OFFERS_VIEW_COST) else Seen.NOTHING
    customer = _customer(user, offer.customer_id)
    return version_shown(draft, variants, customer=customer, day=day, seen=seen)


def offer_comments(user: StaffUser, offer_id: UUID, *, before: UUID | None = None) -> CommentPage:
    """The newest first. `before` is the oldest one that the screen already has."""
    require_permission(user, OFFERS_VIEW)
    offer = get_visible(user, Offer.objects.all(), offer_id)
    comments = offer.comments.select_related("author").order_by("-id")
    if before:
        comments = comments.filter(pk__lt=before)
    read = list(comments[: PAGE + 1])
    rows = [
        CommentShown(
            one.pk, one.author_id, one.author.full_name, one.text, one.line_id, one.created_at
        )
        for one in read[:PAGE]
    ]
    return CommentPage(tuple(rows), has_more=len(read) > PAGE)


def _members(offer: Offer) -> tuple[MemberShown, ...]:
    found = offer.members.select_related("person").order_by("since", "pk")
    shown = [MemberShown(one.person_id, one.person.full_name, Part(one.part)) for one in found]
    return tuple(sorted(shown, key=lambda one: one.part is not Part.LEAD))


def deputies(user: StaffUser, *, day: date) -> list[DeputyShown]:
    require_permission(user, OFFERS_APPROVE)
    return [
        DeputyShown(
            one.pk,
            one.person_id,
            one.person.full_name,
            one.first_day,
            one.last_day,
            one.set_by.full_name,
        )
        for one in deputies_on(day).select_related("person", "set_by").order_by("set_at")
    ]


def decided_by_deputies(user: StaffUser) -> list[DeputyDecision]:
    """What the owner reads after coming back, the newest first."""
    require_permission(user, OFFERS_APPROVE)
    found = _with_people(Approval.objects.filter(as_deputy=True)).order_by("-decided_at")[:PAGE]
    rows = _rows_of(user, {one.version.offer_id for one in found})
    return [
        DeputyDecision(rows[one.version.offer_id], approval_shown(one))
        for one in found
        if one.version.offer_id in rows
    ]


def sent_without_owner(user: StaffUser) -> list[SentWithoutOwner]:
    """Those that nobody has marked as seen, the newest first."""
    require_permission(user, OFFERS_APPROVE)
    unseen = _unapproved().filter(seen_at=None).order_by("-sent_at")[:PAGE]
    rows = _rows_of(user, {one.version.offer_id for one in unseen})
    return [
        SentWithoutOwner(rows[one.version.offer_id], unapproved_shown(one))
        for one in unseen
        if one.version.offer_id in rows
    ]


def _rows_of(user: StaffUser, wanted: Collection[UUID]) -> dict[UUID, OfferRow]:
    offers = visible(user, _with_versions()).filter(pk__in=wanted)
    return {one.id: one for one in _rows(user, list(offers))}


def _unapproved() -> QuerySet[UnapprovedSend]:
    return UnapprovedSend.objects.select_related("version", "sent_by", "seen_by")


def _without_owner(offer: Offer, number: int) -> UnapprovedShown | None:
    found = _unapproved().filter(version__offer=offer, version__number=number).first()
    return unapproved_shown(found) if found else None


def _with_people(approvals: QuerySet[Approval]) -> QuerySet[Approval]:
    return approvals.select_related("version", "asked_by", "decided_by", "opened_by", "undone_by")


def _last_question(offer: Offer, number: int) -> ApprovalShown | None:
    asked = Approval.objects.filter(version__offer=offer, version__number=number)
    last = _with_people(asked).order_by("-asked_at", "-pk").first()
    return approval_shown(last) if last else None


def _seen(user: StaffUser, offer: Offer, version: OfferVersion, day: date) -> Seen:
    if has_permission(user, OFFERS_VIEW_COST):
        return Seen.COSTS
    if version.sent_at:
        return Seen.NOTHING
    # why not for an approver: while it waits they write in it, so they could try one price after
    # another. An approved offer goes back to a draft with the first change.
    waits_for_others = offer.state == OfferState.WAITING and not may_approve(user, day)
    is_closed = waits_for_others or offer.state == OfferState.APPROVED
    return Seen.WARNINGS if is_closed else Seen.NOTHING


def _customer(user: StaffUser, customer_id: UUID | None) -> NamedCustomer | None:
    return named_customers(user, {customer_id}).get(customer_id) if customer_id else None


def _with_versions() -> QuerySet[Offer]:
    # A list does not show the long texts.
    without_texts = OfferVersion.objects.defer("intro", "terms")
    newest_first = without_texts.select_related("issuer", "sent_by").order_by("-number")
    in_order = OfferVariant.objects.order_by("position")
    with_sums = newest_first.prefetch_related(Prefetch("variants", in_order))
    leads = OfferMember.objects.filter(part=Part.LEAD).select_related("person")
    return Offer.objects.prefetch_related(
        Prefetch("versions", with_sums), Prefetch("members", leads, to_attr="leads")
    )


def _found(offers: QuerySet[Offer], filters: OfferFilters) -> QuerySet[Offer]:
    wanted = {
        "state": filters.state,
        "kind": filters.kind,
        "line": filters.line,
        "case_id": filters.case_id,
        "number__icontains": filters.text.strip(),
    }
    return offers.filter(**{name: value for name, value in wanted.items() if value})


def _rows(user: StaffUser, offers: Sequence[Offer]) -> list[OfferRow]:
    cases = named_cases(user, {one.case_id for one in offers})
    customers = named_customers(user, {one.customer_id for one in offers if one.customer_id})
    shows_costs = has_permission(user, OFFERS_VIEW_COST)
    return [
        OfferRow(
            id=one.pk,
            version=one.version,
            number=one.number,
            kind=OfferKind(one.kind),
            line=BusinessLine(one.line),
            state=OfferState(one.state),
            case=cases.get(one.case_id),
            customer=customers.get(one.customer_id) if one.customer_id else None,
            issuer_id=newest.issuer_id,
            issuer_name=newest.issuer.full_name,
            sent_by_name=sender_of(newest),
            lead_id=lead.person_id if lead else None,
            lead_name=lead.person.full_name if lead else None,
            basis=Basis(newest.basis),
            net=the_only.net if the_only else None,
            gross=the_only.gross if the_only else None,
            profit=profit_shown(the_only) if the_only and shows_costs else None,
            version_number=newest.number,
            valid_until=newest.valid_until,
            answer_due_at=one.answer_due_at,
            answer_due_is_exact=one.answer_due_is_exact,
            created_at=one.created_at,
        )
        for one in offers
        # Sliced in memory, because the prefetch has already read all of them.
        for newest in list(one.versions.all())[:1]
        for the_only in [_only_variant(newest)]
        for lead in [next(iter(_leads(one)), None)]
    ]


def _leads(offer: Offer) -> list[OfferMember]:
    """Read by the prefetch of `_with_versions`, so a list asks the database once."""
    found: list[OfferMember] = getattr(offer, "leads")  # noqa: B009 why: an attribute that only the prefetch adds
    return found


def _only_variant(version: OfferVersion) -> OfferVariant | None:
    """A comparison has no common sum, also with one variant."""
    return version.variants.all()[0] if version.layout == Layout.SET else None
