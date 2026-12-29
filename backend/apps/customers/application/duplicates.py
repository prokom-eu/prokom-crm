"""Cards that may be the same customer (docs/06 §1): a list to decide, never a refusal."""

from collections import defaultdict
from collections.abc import Iterable
from uuid import UUID

from django.db.models import Q

from apps.customers.domain.cards import CustomerKind, CustomerState, DuplicateReason
from apps.customers.models import Contact, Customer, DuplicateCandidate
from core.locks import lock_name


def refresh_duplicates(customer: Customer) -> None:
    """Call after every change of what we recognise a customer by."""
    alike = _alike(customer)
    pairs = DuplicateCandidate.objects.filter(Q(first=customer) | Q(second=customer))
    known = {_other(pair, customer): pair for pair in pairs}
    for other, reasons in alike.items():
        pair = known.pop(other, None) or DuplicateCandidate(
            first_id=min(customer.pk, other), second_id=max(customer.pk, other)
        )
        pair.reasons = sorted(reasons)
        pair.save()
    # why: a corrected typo ends the question, but a decision of a person stays.
    gone = [pair.pk for pair in known.values() if not pair.decision]
    DuplicateCandidate.objects.filter(pk__in=gone).delete()


def _other(pair: DuplicateCandidate, customer: Customer) -> UUID:
    return pair.second_id if pair.first_id == customer.pk else pair.first_id


def _alike(customer: Customer) -> dict[UUID, set[DuplicateReason]]:
    people = list(Contact.objects.filter(customer=customer).values_list("phone", "email"))
    phones = {phone for phone, _ in people if phone}
    emails = {email for _, email in people if email}
    # why: two people with the same name are usually two people.
    name = customer.name_key if customer.kind != CustomerKind.PERSON else ""
    _wait_for_others([customer.nip, name, *phones, *emails])

    others = Customer.objects.filter(state=CustomerState.ACTIVE).exclude(pk=customer.pk)
    companies = others.exclude(kind=CustomerKind.PERSON)
    found = {
        DuplicateReason.NIP: others.filter(nip=customer.nip) if customer.nip else others.none(),
        DuplicateReason.NAME: companies.filter(name_key=name) if name else others.none(),
        DuplicateReason.PHONE: others.filter(contacts__phone__in=phones),
        DuplicateReason.EMAIL: others.filter(contacts__email__in=emails),
    }
    alike: defaultdict[UUID, set[DuplicateReason]] = defaultdict(set)
    for reason, customers in found.items():
        for pk in customers.values_list("pk", flat=True):
            alike[pk].add(reason)
    return alike


def _wait_for_others(identifiers: Iterable[str]) -> None:
    """Two people adding the same customer at once would not see each other's card."""
    # why: sorted, so two transactions never wait for each other.
    for identifier in sorted({one for one in identifiers if one}):
        lock_name(f"customers.duplicate:{identifier}")
