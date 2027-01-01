"""The complete list of endpoints that answer without logging in (docs/21 §3).

Entries are full addresses, not view names: a name is not unique, so another view could reuse it.
Adding an address here opens it to the internet: the test of this list has to change too.
"""

PUBLIC_ENDPOINTS = frozenset(
    {
        "api/v1/health",
        # Logging in. The second step checks by itself that the password was given.
        "api/v1/auth/session",
        "api/v1/auth/login",
        "api/v1/auth/logout",
        "api/v1/auth/second-factor/totp",
        "api/v1/auth/second-factor/recovery-code",
        "api/v1/auth/second-factor/passkey/options",
        "api/v1/auth/second-factor/passkey",
        "api/v1/auth/enrollment/totp",
        "api/v1/auth/enrollment/totp/confirm",
        # An offer for whoever has its link. The view checks the token and counts the wrong ones.
        "api/public/v1/offer",
    }
)

# Endpoints that need no permission, only logging in: they concern nothing but the person's own
# account. Everything else names its permission.
OWN_ACCOUNT_ENDPOINTS = frozenset(
    {
        "api/v1/auth/me",
        "api/v1/auth/password",
        "api/v1/auth/recovery-codes",
        "api/v1/auth/second-factor/reset",
        "api/v1/auth/passkeys",
        "api/v1/auth/passkeys/options",
        "api/v1/auth/passkeys/<uuid:pk>",
        "api/v1/me/preferences",
        "api/v1/menu",
        "api/v1/notifications",
        "api/v1/notifications/read",
    }
)

# Endpoints for programs. Only the token of a program opens them, never a person
# (core/api/machines.py). The addresses of apps are here on purpose: one short list to review.
MACHINE_ENDPOINTS = frozenset({"api/bridge/v1/batches"})
