from core.permissions.registry import Permission

MODULES_MANAGE = "modules.manage"
MANAGE = Permission(MODULES_MANAGE, "Włączanie i wyłączanie modułów", frozenset())
