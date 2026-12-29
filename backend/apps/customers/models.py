from enum import StrEnum
from typing import ClassVar

from django.contrib.postgres.fields import ArrayField
from django.contrib.postgres.indexes import GinIndex
from django.db import models
from django.db.models import F, Q

from apps.customers.domain.cards import (
    AddressKind,
    ConsentChannel,
    ConsentPurpose,
    ConsentSource,
    CustomerKind,
    CustomerSource,
    CustomerState,
    DuplicateDecision,
    DuplicateReason,
    ExternalSystem,
)
from core.auth.models import StaffUser
from core.dataclass.fields import confidential, internal, never_for_ai
from core.domain.ids import new_id
from core.domain.lines import BusinessLine


def _choices(values: type[StrEnum]) -> list[tuple[str, str]]:
    return [(value.value, value.value) for value in values]


class Customer(models.Model):
    """A company, a person or an institution: the middle of the whole model."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    kind = internal(models.CharField(max_length=20, choices=_choices(CustomerKind)))
    # Confidential, as everything that names a person: a private customer is a customer too.
    name = confidential(models.CharField(max_length=300))
    short_name = confidential(models.CharField(max_length=100, blank=True))
    # For finding the same company written in another way.
    name_key = confidential(models.CharField(max_length=300, blank=True))
    # why: not unique, because schools buy on the NIP of the commune (docs/04 §3).
    nip = confidential(models.CharField(max_length=10, blank=True))
    regon = confidential(models.CharField(max_length=14, blank=True))
    owner = internal(
        models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="customers")
    )
    # Who works with this customer, so also who may see the card.
    lines = internal(ArrayField(models.CharField(max_length=20, choices=_choices(BusinessLine))))
    source = internal(models.CharField(max_length=20, choices=_choices(CustomerSource)))
    referred_by = internal(
        models.ForeignKey("self", null=True, on_delete=models.PROTECT, related_name="referrals")
    )
    how_to_talk = confidential(models.TextField(blank=True))
    # The buyer from the invoice, when somebody else pays, e.g. the commune for a school.
    payer = internal(
        models.ForeignKey("self", null=True, on_delete=models.PROTECT, related_name="pays_for")
    )
    state = internal(
        models.CharField(
            max_length=20, choices=_choices(CustomerState), default=CustomerState.ACTIVE
        )
    )
    merged_into = internal(
        models.ForeignKey("self", null=True, on_delete=models.PROTECT, related_name="absorbed")
    )
    # Raised by every change of the card, also of its people and addresses.
    version = internal(models.PositiveIntegerField(default=1))
    created_at = internal(models.DateTimeField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(condition=Q(lines__len__gt=0), name="customer_has_a_line"),
            models.CheckConstraint(
                condition=Q(state=CustomerState.MERGED, merged_into__isnull=False)
                | (~Q(state=CustomerState.MERGED) & Q(merged_into__isnull=True)),
                name="customer_merged_says_where",
            ),
            models.CheckConstraint(
                condition=~Q(payer=F("id")) & ~Q(referred_by=F("id")) & ~Q(merged_into=F("id")),
                name="customer_does_not_point_at_itself",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            GinIndex(fields=["lines"], name="customer_lines"),
            models.Index(fields=["nip"], condition=~Q(nip=""), name="customer_nip"),
            models.Index(fields=["name_key"], name="customer_name_key"),
            models.Index(fields=["name", "id"], name="customer_name"),
        ]

    def __str__(self) -> str:
        # why: this text ends up in logs, and the name may be the name of a person.
        return f"Customer {self.pk}"


class Address(models.Model):
    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    customer = internal(
        models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="addresses")
    )
    kind = internal(models.CharField(max_length=20, choices=_choices(AddressKind)))
    street = confidential(models.CharField(max_length=200, blank=True))
    postal_code = confidential(models.CharField(max_length=12, blank=True))
    city = confidential(models.CharField(max_length=100))

    def __str__(self) -> str:
        return f"Address {self.pk}"


class Contact(models.Model):
    """A person on the side of the customer."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    customer = internal(
        models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="contacts")
    )
    first_name = confidential(models.CharField(max_length=100, blank=True))
    last_name = confidential(models.CharField(max_length=100, blank=True))
    # What they do at the customer, e.g. "właścicielka".
    role = confidential(models.CharField(max_length=100, blank=True))
    phone = confidential(models.CharField(max_length=16, blank=True))
    email = confidential(models.CharField(max_length=254, blank=True))
    is_main = internal(models.BooleanField(default=False))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["customer"], condition=Q(is_main=True), name="contact_one_is_main"
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["phone"], condition=~Q(phone=""), name="contact_phone"),
            models.Index(fields=["email"], condition=~Q(email=""), name="contact_email"),
        ]

    def __str__(self) -> str:
        return f"Contact {self.pk}"


class Consent(models.Model):
    """One yes of one person. Taking it back closes the row, and a new yes is a new row."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    contact = internal(
        models.ForeignKey(Contact, on_delete=models.PROTECT, related_name="consents")
    )
    channel = internal(models.CharField(max_length=20, choices=_choices(ConsentChannel)))
    purpose = internal(models.CharField(max_length=20, choices=_choices(ConsentPurpose)))
    source = internal(models.CharField(max_length=20, choices=_choices(ConsentSource)))
    # The phone or the e-mail that the consent is for; empty for the portal.
    given_for = confidential(models.CharField(max_length=254, blank=True))
    # Which text the person agreed to.
    text_version = internal(models.CharField(max_length=40))
    given_at = internal(models.DateTimeField())
    withdrawn_at = internal(models.DateTimeField(null=True))
    # The person has not said no: only the phone or the e-mail that the consent was for is gone.
    ended_by_new_address = internal(models.BooleanField(default=False))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["contact", "channel", "purpose"],
                condition=Q(withdrawn_at=None),
                name="consent_one_is_valid",
            ),
            models.CheckConstraint(
                condition=Q(withdrawn_at=None) | Q(withdrawn_at__gte=F("given_at")),
                name="consent_withdrawn_after_given",
            ),
        ]


class ExternalRef(models.Model):
    """The same customer in another program of the company. Written by the import (step 1.2)."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    customer = internal(
        models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="external_refs")
    )
    system = internal(models.CharField(max_length=20, choices=_choices(ExternalSystem)))
    # Confidential, because a symbol in another program may be made of a name.
    external_id = confidential(models.CharField(max_length=100))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["system", "external_id"], name="externalref_points_at_one_card"
            ),
        ]


class DuplicateCandidate(models.Model):
    """Two cards that may be one customer. A person decides, never the system."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    # The older card comes first, so one pair cannot be on the list twice.
    first = internal(models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="+"))
    second = internal(models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="+"))
    reasons = internal(
        ArrayField(models.CharField(max_length=10, choices=_choices(DuplicateReason)))
    )
    # Empty: it still waits.
    decision = internal(
        models.CharField(max_length=10, choices=_choices(DuplicateDecision), blank=True)
    )
    decided_by = internal(
        models.ForeignKey(StaffUser, null=True, on_delete=models.PROTECT, related_name="+")
    )
    decided_at = internal(models.DateTimeField(null=True))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["first", "second"], name="duplicate_pair_once"),
            models.CheckConstraint(
                condition=Q(first__lt=F("second")), name="duplicate_pair_in_order"
            ),
            models.CheckConstraint(
                condition=Q(decision="", decided_by=None, decided_at=None)
                | (~Q(decision="") & Q(decided_by__isnull=False, decided_at__isnull=False)),
                name="duplicate_decision_has_an_author",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["second"], name="duplicate_second"),
        ]


class CustomerMerge(models.Model):
    """What moved from one card to the other, so it can go back."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    source = internal(models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="+"))
    target = internal(models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="merges"))
    # The version right after merging. Another one means that somebody has changed the card.
    target_version = internal(models.PositiveIntegerField())
    # Identifiers of people, addresses and references.
    moved = internal(models.JSONField())
    # Fields of the target as they were, with names and numbers of the customer.
    target_before = never_for_ai(models.JSONField())
    merged_by = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    merged_at = internal(models.DateTimeField())
    undone_at = internal(models.DateTimeField(null=True))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["source"], condition=Q(undone_at=None), name="merge_one_is_valid"
            ),
        ]
