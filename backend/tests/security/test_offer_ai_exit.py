"""What an AI model may read of an offer (docs/05 §5, docs/10 §3)."""

import pytest

from apps.offers.models import Offer, OfferLine, OfferVariant, OfferVersion
from core.dataclass.ai import fields_for_ai
from core.dataclass.classes import DataClass

FOR_THE_TEAM = {DataClass.PUBLIC, DataClass.INTERNAL}


def test_words_of_a_customer_and_to_a_customer_stay_inside() -> None:
    """They may name a person, and nobody checks that before a model reads them."""
    assert fields_for_ai(OfferVersion(), allowed=FOR_THE_TEAM).keys().isdisjoint({"intro", "terms"})
    assert "rejected_because" not in fields_for_ai(Offer(), allowed=FOR_THE_TEAM)


@pytest.mark.parametrize(
    ("record", "secrets"),
    [
        (
            OfferLine(),
            {
                "purchase_net",
                "purchase_since",
                "purchase_valid_to",
                "purchase_source",
                "supplier",
                "internal_note",
            },
        ),
        (
            OfferVariant(),
            {
                "sale_net",
                "cost_net",
                "profit",
                "margin_percent",
                "markup_percent",
                "unknown_lines",
            },
        ),
    ],
    ids=["line", "variant"],
)
def test_costs_stay_inside(record: OfferLine | OfferVariant, secrets: set[str]) -> None:
    left = fields_for_ai(record, allowed=FOR_THE_TEAM).keys()

    assert left.isdisjoint(secrets)
    assert secrets <= {field.name for field in record._meta.concrete_fields}
