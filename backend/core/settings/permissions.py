from core.permissions.registry import Permission

SETTINGS_MANAGE = "settings.manage"
MANAGE = Permission(SETTINGS_MANAGE, "Zmiana ustawień firmy", frozenset())
