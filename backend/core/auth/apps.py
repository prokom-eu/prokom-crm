from django.apps import AppConfig


class CoreAuthConfig(AppConfig):
    name = "core.auth"
    # why: Django's own accounts application already has the label "auth".
    label = "core_auth"
    verbose_name = "Konta pracowników"
