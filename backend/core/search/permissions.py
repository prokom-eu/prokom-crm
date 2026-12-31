from core.permissions.registry import Permission
from core.permissions.roles import Role

SEARCH_USE = "search.use"
# why everybody: each source has its own right, so without them the answer is empty.
USE = Permission(SEARCH_USE, "Szukanie w pasku u góry", set(Role))
