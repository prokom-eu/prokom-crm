from ipaddress import ip_address

from django.conf import settings
from django.http import HttpRequest


def client_address(request: HttpRequest) -> str:
    """The address behind our Nginx. An ordinary header is never trusted: anybody can send it."""
    connection = str(request.META.get("REMOTE_ADDR", ""))
    if settings.CLIENT_ADDRESS_HEADER is None:
        return connection
    try:
        return str(ip_address(request.META.get(settings.CLIENT_ADDRESS_HEADER, "")))
    except ValueError:
        return connection
