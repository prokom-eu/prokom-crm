"""The complete list of endpoints that answer without logging in (docs/21 §3).

Entries are full addresses, not view names: a name is not unique, so another view could reuse it.
Adding an address here opens it to the internet: the test of this list has to change too.
"""

PUBLIC_ENDPOINTS = frozenset({"api/v1/health"})
