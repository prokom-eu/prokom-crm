"""People and customers for tests of more than one app. An app does not reach into the tests of
another one, so what they share is here. Everybody is made up.
"""

from apps.customers.application.dto import PersonData
from apps.customers.models import Address, Customer
from apps.customers.tests.builders import ANNA, NIP, as_, boss, card, customer, merged, seller

MARIA = PersonData(first_name="Maria", phone="600 000 002")

__all__ = [
    "ANNA",
    "MARIA",
    "NIP",
    "as_",
    "boss",
    "card",
    "customer",
    "merged",
    "rename_customers",
    "seller",
]


def rename_customers(name: str) -> None:
    """As if somebody had just changed every card, also its NIP and addresses."""
    Customer.objects.update(name=name, nip="")
    Address.objects.update(street="Inna 1", city="Inne Miasto")
