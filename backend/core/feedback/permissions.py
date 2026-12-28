from core.permissions.registry import Permission
from core.permissions.roles import Role

FEEDBACK_SEND = "feedback.send"
SEND = Permission(FEEDBACK_SEND, "Wysyłanie uwag o ekranach", set(Role))
