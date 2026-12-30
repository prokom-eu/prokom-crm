"""Cards that may be the same customer (docs/06 §1): a list to decide, never a refusal."""

from collections import defaultdict
from collections.abc import Iterable
from itertools import chain
from uuid import UUID

from django.db.models import Q

from apps.customers.domain.cards import CustomerKind, CustomerState, DuplicateReason
from apps.customers.models import Contact, Customer, DuplicateCandidate
from core.locks import lock_name


def identifiers_of(customer: Customer) -> set[str]:
    """What we recognise the customer by."""
    people = Contact.objects.filter(customer=customer).values_list("phone", "email")
    return {customer.nip, _company_name(customer), *chain.from_iterable(people)} - {""}


def refresh_duplicates(*customers: Customer, left: Iterable[str] = ()) -> None:
    """Call after every change of what we recognise a customer by; `left` is what it was before."""
    # why: two people adding the same customer at once would not see each other's card. All at once
    # and sorted, so two transactions never wait for each other.
    for identifier in sorted({*left}.union(*map(identifiers_of, customers))):
        lock_name(f"customers.duplicate:{identifier}")
    for customer in customers:
        _refresh(customer)


def _refresh(customer: Customer) -> None:
    alike = _alike(customer)
    pairs = DuplicateCandidate.objects.filter(Q(first=customer) | Q(second=customer))
    known = {_other(pair, customer): pair.pk for pair in pairs}
    for other, why in alike.items():
        reasons = sorted(why)
        if other in known:
            # why: only the reasons, because somebody may be deciding about this pair right now.
            pairs.filter(pk=known[other]).update(reasons=reasons)
        else:
            DuplicateCandidate.objects.create(
                first_id=min(customer.pk, other), second_id=max(customer.pk, other), reasons=reasons
            )
    # why: a corrected typo ends the question, but a decision of a person stays.
    gone = [pk for other, pk in known.items() if other not in alike]
    pairs.filter(pk__in=gone, decision="").delete()


def _company_name(customer: Customer) -> str:
    # why: two people with the same name are usually two people.
    return customer.name_key if customer.kind != CustomerKind.PERSON else ""


def _other(pair: DuplicateCandidate, customer: Customer) -> UUID:
    return pair.second_id if pair.first_id == customer.pk else pair.first_id


def _alike(customer: Customer) -> dict[UUID, set[DuplicateReason]]:
    people = list(Contact.objects.filter(customer=customer).values_list("phone", "email"))
    phones = {phone for phone, _ in people if phone}
    emails = {email for _, email in people if email}
    name = _company_name(customer)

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
