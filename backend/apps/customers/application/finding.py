"""Parts of a question about cards, the same for the list and for the bar at the top."""

from django.db.models import CharField, Exists, OuterRef, Q, Subquery, Value
from django.db.models.functions import Coalesce

from apps.customers.domain.cards import AddressKind
from apps.customers.domain.identity import name_key
from apps.customers.models import Address, Contact

# why: two digits fit half of all numbers.
_FEWEST_DIGITS = 3


def says(text: str) -> Q:
    """The name, the NIP, the phone or the e-mail."""
    people = Contact.objects.filter(customer=OuterRef("pk"))
    if "@" in text:
        return Q(Exists(people.filter(email__contains=text.strip().lower())))
    # Ways of writing the country: PL before a NIP, 00 before a phone.
    number = text.strip().upper().removeprefix("PL")
    digits = "".join(sign for sign in number if sign.isascii() and sign.isdigit()).removeprefix(
        "00"
    )
    key = name_key(text)
    # Text of signs only, or of a legal form only, finds nothing rather than everybody.
    says = Q(name_key__contains=key) if key else Q(pk__in=[])
    if len(digits) >= _FEWEST_DIGITS and not any(sign.isalpha() for sign in number):
        says |= Q(nip__startswith=digits) | Q(Exists(people.filter(phone__contains=digits)))
    return says


def city_of_card() -> Coalesce:
    addresses = Address.objects.filter(customer=OuterRef("pk")).order_by("id").values("city")
    headquarters = addresses.filter(kind=AddressKind.HEADQUARTERS)
    return Coalesce(
        Subquery(headquarters[:1]),
        Subquery(addresses[:1]),
        Value(""),
        output_field=CharField(),
    )
