from core.modules.registry import Module
from core.permissions.registry import Permission

MODULE = Module("bridge", "Program w firmie", on_from_start=True)

# why: no roles, so only the owner of the system: a token lets in everything a computer sends.
BRIDGE_MANAGE = "bridge.manage"
MANAGE = Permission(BRIDGE_MANAGE, "Komputery, które wysyłają dane z firmy", frozenset())

# For the program in the company, never for a role.
BRIDGE_DELIVER = "bridge.deliver"
DELIVER = Permission(BRIDGE_DELIVER, "Przyjmowanie paczek z firmy", frozenset())
