from core.permissions.registry import Permission
from core.permissions.roles import Role

SEARCH_USE = "search.use"
# why not everybody: who only counts time has nothing to look for. Each source has its own right.
USE = Permission(SEARCH_USE, "Szukanie w pasku u góry", {Role.SALES, Role.SHOP})
