"""The complete list of endpoints that answer without logging in (docs/21 §3).

Adding a name here opens the endpoint to the internet: the test of this list has to change too.
"""

PUBLIC_ENDPOINTS = frozenset({"health"})
