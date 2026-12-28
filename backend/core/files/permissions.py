from core.permissions.registry import Permission
from core.permissions.roles import Role

FILES_USE = "files.use"
# Only opens the door; the record a file belongs to decides about the file.
USE = Permission(FILES_USE, "Dodawanie i pobieranie plików", {Role.SALES, Role.SHOP})
