from decimal import Decimal
from enum import StrEnum
from typing import ClassVar

from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import Q

from apps.offers.domain.approval import Change, Decision, WithoutReason
from apps.offers.domain.content import Block, Layout, LineKind, every_block
from apps.offers.domain.countdown import Step
from apps.offers.domain.mailing import WhyNotMailed
from apps.offers.domain.pricing import Basis
from apps.offers.domain.states import OfferKind, OfferState
from apps.offers.domain.team import Part
from core.auth.models import StaffUser
from core.dataclass.fields import confidential, internal, never_for_ai, public
from core.domain.ids import new_id
from core.domain.lines import BusinessLine


def _choices(values: type[StrEnum]) -> list[tuple[str, str]]:
    return [(value.value, value.value) for value in values]


def _amount() -> models.DecimalField:
    return models.DecimalField(max_digits=12, decimal_places=2)


def _maybe_amount() -> models.DecimalField[Decimal | None, Decimal | None]:
    return models.DecimalField(max_digits=12, decimal_places=2, null=True)


def _maybe_percent() -> models.DecimalField[Decimal | None, Decimal | None]:
    # why: a sale of one grosz with a large cost gives a margin of many digits.
    return models.DecimalField(max_digits=20, decimal_places=2, null=True)


class OfferNumber(models.Model):
    """The last number given in one line and one month."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    line = internal(models.CharField(max_length=20, choices=_choices(BusinessLine)))
    year = internal(models.PositiveSmallIntegerField())
    month = internal(models.PositiveSmallIntegerField())
    last = internal(models.PositiveIntegerField(default=0))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["line", "year", "month"], name="offer_number_counter"),
        ]

    def __str__(self) -> str:
        return f"{self.line} {self.year}/{self.month}: {self.last}"


class Offer(models.Model):
    """One proposal for a customer. What it says is in its versions."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    number = public(models.CharField(max_length=40, unique=True))
    kind = internal(models.CharField(max_length=20, choices=_choices(OfferKind)))
    # why: other apps keep them (docs/03 §3).
    case_id = internal(models.UUIDField())
    customer_id = internal(models.UUIDField(null=True))
    # Copied from the case, where it never changes: it says who sees the offer.
    line = internal(models.CharField(max_length=20, choices=_choices(BusinessLine)))
    state = internal(
        models.CharField(max_length=20, choices=_choices(OfferState), default=OfferState.DRAFT)
    )
    # Counts the saves, so two people do not overwrite each other. Not `OfferVersion.number`.
    version = internal(models.PositiveIntegerField(default=1))
    # Until when the customer waits for the offer. Empty for a quick one.
    answer_due_at = internal(models.DateTimeField(null=True))
    # The customer has named the hour, so it does not wait for the working hours of the company.
    answer_due_is_exact = internal(models.BooleanField(default=False))
    # The number of the version whose near end the system has already told about.
    ending_told_for = internal(models.PositiveSmallIntegerField(null=True))
    accepted_variant = internal(
        models.ForeignKey(
            "offers.OfferVariant", on_delete=models.PROTECT, null=True, related_name="+"
        )
    )
    # What the customer said when they last refused. Confidential like every sentence about a
    # person; the page for the customer (step 1.16) lists its fields and leaves this one out.
    rejected_because = confidential(models.CharField(max_length=500, blank=True))
    created_by = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    created_at = internal(models.DateTimeField())

    class Meta:
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["line", "state", "-id"], name="offer_line_state"),
            models.Index(fields=["case_id"], name="offer_of_case"),
        ]

    def __str__(self) -> str:
        return f"Offer {self.pk}"


class OfferMember(models.Model):
    """Somebody who works on an offer. An offer without a lead waits for whoever takes it."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    offer = internal(models.ForeignKey(Offer, on_delete=models.PROTECT, related_name="members"))
    person = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    part = internal(models.CharField(max_length=10, choices=_choices(Part)))
    since = internal(models.DateTimeField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["offer", "person"], name="offer_member_once"),
            models.UniqueConstraint(
                fields=["offer"], condition=Q(part=Part.LEAD), name="offer_member_one_lead"
            ),
        ]

    def __str__(self) -> str:
        return f"OfferMember {self.pk}"


class OfferComment(models.Model):
    """What the team writes to each other about an offer. Never for the customer."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    offer = internal(models.ForeignKey(Offer, on_delete=models.PROTECT, related_name="comments"))
    author = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    text = confidential(models.TextField())
    # why no key: the line may be taken off the offer, and the talk about it stays.
    line_id = internal(models.UUIDField(null=True))
    created_at = internal(models.DateTimeField())

    class Meta:
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["offer", "-id"], name="offer_comment_newest"),
        ]

    def __str__(self) -> str:
        return f"OfferComment {self.pk}"


class OfferVersion(models.Model):
    """What the offer says at a given time. Only the newest one may still change."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    offer = internal(models.ForeignKey(Offer, on_delete=models.PROTECT, related_name="versions"))
    number = public(models.PositiveSmallIntegerField())
    basis = public(models.CharField(max_length=10, choices=_choices(Basis)))
    # Whose name the customer reads. The phone is of the company (docs/16, S119).
    issuer = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    # The last day on which the customer may still accept it.
    valid_until = public(models.DateField())
    layout = public(models.CharField(max_length=20, choices=_choices(Layout), default=Layout.SET))
    # Those that are turned on.
    blocks = internal(
        ArrayField(
            models.CharField(max_length=20, choices=_choices(Block)),
            default=every_block,
            blank=True,
        )
    )
    # why confidential, though the customer reads them: people write names and what was agreed, so
    # neither an AI model nor a list of fields takes them by itself. The page for the customer
    # (step 1.16) names both of them.
    intro = confidential(models.TextField(blank=True))
    terms = confidential(models.TextField(blank=True))
    # One sentence, when a repair would do for the customer. On the page only with its block.
    cheaper_way = confidential(models.CharField(max_length=300, blank=True))
    created_at = internal(models.DateTimeField())
    # Whoever got it: the offer may later go to somebody else. Empty for a draft.
    customer_id = internal(models.UUIDField(null=True))
    # Names as they were while sending; empty for a draft, which takes them from the cards.
    issuer_name = confidential(models.CharField(max_length=150, blank=True))
    buyer_name = confidential(models.CharField(max_length=300, blank=True))
    buyer_nip = confidential(models.CharField(max_length=10, blank=True))
    buyer_address = confidential(models.CharField(max_length=320, blank=True))
    # From then on nothing here changes, nor in the variants and lines; the database refuses it.
    sent_at = internal(models.DateTimeField(null=True))
    sent_by = internal(
        models.ForeignKey(StaffUser, on_delete=models.PROTECT, null=True, related_name="+")
    )

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["offer", "number"], name="offer_version_number"),
        ]

    def __str__(self) -> str:
        return f"OfferVersion {self.pk}"


class OfferLink(models.Model):
    """Opens one version without an account, to the last day of the offer."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    version = internal(
        models.OneToOneField(OfferVersion, on_delete=models.PROTECT, related_name="link")
    )
    # Finds the offer when somebody comes with the token.
    token_digest = never_for_ai(models.CharField(max_length=64, unique=True))
    # The token itself, to show the same link again; unreadable without the key of the server.
    token_sealed = never_for_ai(models.CharField(max_length=255))
    made_at = internal(models.DateTimeField())
    # The customer has refused. It stays closed also when the offer gets a new version.
    closed_at = internal(models.DateTimeField(null=True))

    def __str__(self) -> str:
        return f"OfferLink {self.pk}"


class OfferPdf(models.Model):
    """The file that went out with a version. Only added: the database refuses every change."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    version = internal(
        models.OneToOneField(OfferVersion, on_delete=models.PROTECT, related_name="pdf")
    )
    # Key of the content in the storage of files.
    sha256 = never_for_ai(models.CharField(max_length=64))
    size = internal(models.PositiveIntegerField())
    made_at = internal(models.DateTimeField())

    def __str__(self) -> str:
        return f"OfferPdf {self.pk}"


class OfferMail(models.Model):
    """One mail to the customer that a person has asked for. The system sends it a moment later."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    version = internal(
        models.ForeignKey(OfferVersion, on_delete=models.PROTECT, related_name="mails")
    )
    to = confidential(models.EmailField())
    subject = confidential(models.CharField(max_length=200))
    # As the person wrote it. why: the link is added while sending, because whoever reads the
    # database must not be able to open an offer.
    text = confidential(models.TextField())
    asked_by = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    asked_at = internal(models.DateTimeField())
    # Both empty while it waits.
    went_out_at = internal(models.DateTimeField(null=True))
    failed_at = internal(models.DateTimeField(null=True))
    failed_because = internal(
        models.CharField(max_length=20, choices=_choices(WhyNotMailed), blank=True)
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["asked_at", "id"]

    def __str__(self) -> str:
        return f"OfferMail {self.pk}"


class OfferVariant(models.Model):
    """Lines with one sum. The sums are counted at every save, so a sent offer keeps its own."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    version = internal(
        models.ForeignKey(OfferVersion, on_delete=models.CASCADE, related_name="variants")
    )
    position = internal(models.PositiveSmallIntegerField())
    name = public(models.CharField(max_length=100, blank=True))
    net = public(_amount())
    vat = public(_amount())
    gross = public(_amount())
    # One entry for each VAT rate, amounts as texts.
    by_rate = public(models.JSONField(default=list, blank=True))
    # Of the lines whose cost is known (docs/07 §3). Empty when it cannot be counted.
    sale_net = confidential(_maybe_amount())
    cost_net = confidential(_maybe_amount())
    profit = confidential(_maybe_amount())
    margin_percent = confidential(_maybe_percent())
    markup_percent = confidential(_maybe_percent())
    unknown_lines = confidential(models.PositiveSmallIntegerField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["version", "position"], name="offer_variant_position"),
        ]

    def __str__(self) -> str:
        return f"OfferVariant {self.pk}"


class OfferLine(models.Model):
    """A copy of what we sell, so a change in the catalog does not change the offer."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    variant = internal(
        models.ForeignKey(OfferVariant, on_delete=models.CASCADE, related_name="lines")
    )
    position = internal(models.PositiveSmallIntegerField())
    # Counts the changes of this line, so two people may work on two lines at once.
    version = internal(models.PositiveIntegerField(default=1))
    kind = internal(models.CharField(max_length=20, choices=_choices(LineKind)))
    # The product or the service it was copied from; empty when somebody has typed it.
    catalog_id = internal(models.UUIDField(null=True))
    name = public(models.CharField(max_length=300))
    description = public(models.TextField(blank=True))
    parameters = public(models.JSONField(default=list, blank=True))
    unit = public(models.CharField(max_length=20, blank=True))
    vat_rate = public(models.CharField(max_length=4, blank=True))
    quantity = public(models.DecimalField(max_digits=9, decimal_places=3, null=True))
    # As somebody typed it, before the discount.
    unit_price = public(_maybe_amount())
    entered_as = internal(models.CharField(max_length=10, choices=_choices(Basis), blank=True))
    discount_percent = public(models.DecimalField(max_digits=5, decimal_places=2, default=0))
    # Counted: for one piece after the discount, and for all of them in the basis of the offer.
    unit_net = public(_maybe_amount())
    unit_gross = public(_maybe_amount())
    value = public(_maybe_amount())
    # What it costs us. Only for a person with `offers.view_cost`, never for the customer.
    purchase_net = confidential(_maybe_amount())
    purchase_since = confidential(models.DateField(null=True))
    purchase_valid_to = confidential(models.DateField(null=True))
    purchase_source = confidential(models.CharField(max_length=20, blank=True))
    supplier = confidential(models.CharField(max_length=100, blank=True))
    internal_note = confidential(models.TextField(blank=True))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["variant", "position"], name="offer_line_position"),
            models.CheckConstraint(
                condition=Q(kind=LineKind.TEXT, unit_price=None, value=None, purchase_net=None)
                | ~Q(kind=LineKind.TEXT)
                & Q(quantity__gt=0, unit_price__gte=0, value__isnull=False),
                name="offer_line_has_a_price_or_is_a_text",
            ),
        ]

    def __str__(self) -> str:
        return f"OfferLine {self.pk}"


class Approval(models.Model):
    """One question to the owner of the company about one version. Nothing is ever deleted."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    version = internal(
        models.ForeignKey(OfferVersion, on_delete=models.PROTECT, related_name="approvals")
    )
    asked_by = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    asked_at = internal(models.DateTimeField())
    # Empty while the offer waits.
    decision = internal(models.CharField(max_length=20, choices=_choices(Decision), blank=True))
    decided_by = internal(
        models.ForeignKey(StaffUser, on_delete=models.PROTECT, null=True, related_name="+")
    )
    decided_at = internal(models.DateTimeField(null=True))
    # Decided by a deputy, so the owner finds it on the list after coming back.
    as_deputy = internal(models.BooleanField(default=False))
    # What has to be corrected.
    note = confidential(models.TextField(blank=True))
    # When an approver has opened it: the team reads that somebody is already on it.
    opened_at = internal(models.DateTimeField(null=True))
    opened_by = internal(
        models.ForeignKey(StaffUser, on_delete=models.PROTECT, null=True, related_name="+")
    )
    # The last step of the countdown that the system has told about.
    told_step = internal(
        models.CharField(max_length=20, choices=_choices(Step), default=Step.ASKED)
    )
    told_count = internal(models.PositiveIntegerField(default=0))
    # When the system told that the offer is approved and nobody has sent it.
    unsent_told_at = internal(models.DateTimeField(null=True))
    # An approval that somebody has undone by a later change, and what has changed.
    undone_at = internal(models.DateTimeField(null=True))
    undone_by = internal(
        models.ForeignKey(StaffUser, on_delete=models.PROTECT, null=True, related_name="+")
    )
    changed = internal(
        ArrayField(
            models.CharField(max_length=20, choices=_choices(Change)), default=list, blank=True
        )
    )

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["version"],
                condition=Q(decision__in=["", Decision.APPROVED], undone_at=None),
                name="offer_approval_one_in_force",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["-decided_at"], condition=Q(as_deputy=True), name="offer_approved_by_deputy"
            ),
        ]

    def __str__(self) -> str:
        return f"Approval {self.pk}"


class ApprovalDelegate(models.Model):
    """Who approves while an owner is away. Both days count."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    person = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    first_day = internal(models.DateField())
    last_day = internal(models.DateField())
    set_by = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    set_at = internal(models.DateTimeField())
    # Back earlier, or another person has taken over.
    ended_at = internal(models.DateTimeField(null=True))

    def __str__(self) -> str:
        return f"ApprovalDelegate {self.pk}"


class UnapprovedSend(models.Model):
    """A version that has gone out without the owner of the company. Only added, never deleted."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    version = internal(
        models.OneToOneField(OfferVersion, on_delete=models.PROTECT, related_name="unapproved")
    )
    reason = internal(models.CharField(max_length=20, choices=_choices(WithoutReason)))
    words = confidential(models.CharField(max_length=500, blank=True))
    sent_by = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    sent_at = internal(models.DateTimeField())
    # The deadline at that moment; together they say how much time was left.
    answer_due_at = internal(models.DateTimeField(null=True))
    # Until then it stays on the list of the owner.
    seen_at = internal(models.DateTimeField(null=True))
    seen_by = internal(
        models.ForeignKey(StaffUser, on_delete=models.PROTECT, null=True, related_name="+")
    )

    class Meta:
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["-sent_at"], condition=Q(seen_at=None), name="offer_unapproved_unseen"
            ),
        ]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=~Q(reason=WithoutReason.OTHER) | ~Q(words=""),
                name="offer_unapproved_has_a_reason",
            ),
        ]

    def __str__(self) -> str:
        return f"UnapprovedSend {self.pk}"
