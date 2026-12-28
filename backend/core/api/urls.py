from django.urls import include, path

from core.api.views import HealthView
from core.modules.api.views import MenuView
from core.notifications.api.views import NotificationsView, ReadNotificationsView

urlpatterns = [
    path("health", HealthView.as_view(), name="health"),
    path("auth/", include("core.auth.api.urls")),
    path("menu", MenuView.as_view()),
    path("notifications", NotificationsView.as_view()),
    path("notifications/read", ReadNotificationsView.as_view()),
]
