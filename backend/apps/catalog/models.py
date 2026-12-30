from enum import StrEnum
from typing import ClassVar

from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower

from apps.catalog.domain.kinds import PriceSource, ProductSource
from core.auth.models import StaffUser
from core.dataclass.fields import confidential, internal, public
from core.domain.ids import new_id
from core.domain.lines import BusinessLine


def _choices(values: type[StrEnum]) -> list[tuple[str, str]]:
    return [(value.value, value.value) for value in values]


def _amount() -> models.DecimalField:
    return models.DecimalField(max_digits=12, decimal_places=2)


class Product(models.Model):
    """A thing that we sell. An offer copies it, so a change here does not change an old offer."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    name = public(models.CharField(max_length=300))
    # As GTIN-13, or as it was typed when it has a mistake. Not unique on purpose.
    ean = public(models.CharField(max_length=40, blank=True))
    ean_is_valid = internal(models.BooleanField(default=True))
    maker_symbol = public(models.CharField(max_length=100, blank=True))
    brand = public(models.CharField(max_length=100, blank=True))
    category = public(models.CharField(max_length=100, blank=True))
    # Name and value, in the order in which they are shown.
    parameters = public(models.JSONField(default=list, blank=True))
    vat_rate = public(models.CharField(max_length=4))
    unit = public(models.CharField(max_length=20))
    source = internal(models.CharField(max_length=20, choices=_choices(ProductSource)))
    # The number in the file it came from, so the same file read again changes nothing.
    import_key = internal(models.CharField(max_length=100, blank=True))
    # What the search looks through: the name, the brand and the symbol without accents.
    search_text = internal(models.CharField(max_length=600))
    version = internal(models.PositiveIntegerField(default=1))
    created_at = internal(models.DateTimeField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["import_key"], condition=~Q(import_key=""), name="product_import_key"
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["name", "id"], name="product_name"),
            models.Index(fields=["ean"], condition=~Q(ean=""), name="product_ean"),
        ]

    def __str__(self) -> str:
        return f"Product {self.pk}"


class PurchasePrice(models.Model):
    """What we paid or would pay. Never changed: a new price is a new row."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    product = internal(models.ForeignKey(Product, on_delete=models.PROTECT, related_name="prices"))
    supplier = confidential(models.CharField(max_length=100, blank=True))
    net = confidential(_amount())
    currency = confidential(models.CharField(max_length=3, default="PLN"))
    source = internal(models.CharField(max_length=20, choices=_choices(PriceSource)))
    valid_from = internal(models.DateField())
    # Only for a price list with an end.
    valid_to = internal(models.DateField(null=True))
    added_by = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    added_at = internal(models.DateTimeField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(condition=Q(net__gte=0), name="purchase_price_not_negative"),
            models.CheckConstraint(
                condition=Q(valid_to=None) | Q(valid_to__gte=F("valid_from")),
                name="purchase_price_ends_after_start",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["product", "-valid_from", "-id"], name="purchase_price_on_day"),
        ]

    def __str__(self) -> str:
        return f"PurchasePrice {self.pk}"


class ServiceItem(models.Model):
    """Work with a price, e.g. installing a camera. The amounts are in `ServiceRate`."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    name = public(models.CharField(max_length=200))
    description = public(models.CharField(max_length=300, blank=True))
    # Empty for every line, e.g. a visit at the customer.
    line = internal(models.CharField(max_length=20, choices=_choices(BusinessLine), blank=True))
    unit = public(models.CharField(max_length=20))
    vat_rate = public(models.CharField(max_length=4))
    version = internal(models.PositiveIntegerField(default=1))
    created_at = internal(models.DateTimeField())

    class Meta:
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["name", "id"], name="service_name")
        ]

    def __str__(self) -> str:
        return f"ServiceItem {self.pk}"


class ServiceRate(models.Model):
    """Never changed: a new rate is a new row with the day from which it counts."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    service = internal(
        models.ForeignKey(ServiceItem, on_delete=models.PROTECT, related_name="rates")
    )
    net = public(_amount())
    # What an hour of our people and the way there cost the company.
    cost_net = confidential(_amount())
    minutes = internal(models.PositiveIntegerField())
    # A made-up starting amount, until the owner of the company agrees the real one.
    is_example = internal(models.BooleanField(default=False))
    valid_from = internal(models.DateField())
    added_by = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    added_at = internal(models.DateTimeField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(net__gte=0, cost_net__gte=0), name="service_rate_not_negative"
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["service", "-valid_from", "-id"], name="service_rate_on_day"),
        ]

    def __str__(self) -> str:
        return f"ServiceRate {self.pk}"


class Bundle(models.Model):
    """Things and work sold together, e.g. a cash register with its registration."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    name = public(models.CharField(max_length=200))
    version = internal(models.PositiveIntegerField(default=1))
    created_at = internal(models.DateTimeField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(Lower("name"), name="bundle_name_in_any_letters"),
        ]

    def __str__(self) -> str:
        return f"Bundle {self.pk}"


class BundleItem(models.Model):
    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    bundle = internal(models.ForeignKey(Bundle, on_delete=models.CASCADE, related_name="items"))
    position = internal(models.PositiveSmallIntegerField())
    product = internal(
        models.ForeignKey(Product, null=True, on_delete=models.PROTECT, related_name="+")
    )
    service = internal(
        models.ForeignKey(ServiceItem, null=True, on_delete=models.PROTECT, related_name="+")
    )
    quantity = public(models.DecimalField(max_digits=9, decimal_places=3))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["bundle", "position"], name="bundle_item_position"),
            models.CheckConstraint(
                condition=Q(product=None, service__isnull=False)
                | Q(product__isnull=False, service=None),
                name="bundle_item_is_one_thing",
            ),
            models.CheckConstraint(condition=Q(quantity__gt=0), name="bundle_item_has_quantity"),
        ]

    def __str__(self) -> str:
        return f"BundleItem {self.pk}"
