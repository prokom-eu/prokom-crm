"""People and customers for tests of more than one app. An app does not reach into the tests of
another one, so what they share is here. Everybody is made up.
"""

from apps.customers.tests.builders import NIP, as_, boss, card, customer, merged, seller

__all__ = ["NIP", "as_", "boss", "card", "customer", "merged", "seller"]
