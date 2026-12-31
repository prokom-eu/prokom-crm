"""Words of this app that other apps may use when they call its actions (docs/03 §3)."""

from apps.customers.domain.cards import AddressKind, CustomerKind, CustomerSource

__all__ = ["AddressKind", "CustomerKind", "CustomerSource"]
