from django.urls import include, path

from core.api.views import HealthView
from core.command.api.views import SentenceView
from core.feedback.api.views import FeedbackView
from core.files.api.views import FilesView, FileView
from core.modules.api.views import MenuView
from core.notifications.api.views import NotificationsView, ReadNotificationsView
from core.preferences.api.views import PreferencesView
from core.search.api.views import SearchView

urlpatterns = [
    path("health", HealthView.as_view(), name="health"),
    path("auth/", include("core.auth.api.urls")),
    path("feedback", FeedbackView.as_view()),
    path("files", FilesView.as_view()),
    path("files/<uuid:pk>", FileView.as_view()),
    path("me/preferences", PreferencesView.as_view()),
    path("menu", MenuView.as_view()),
    path("notifications", NotificationsView.as_view()),
    path("notifications/read", ReadNotificationsView.as_view()),
    path("command/parse", SentenceView.as_view()),
    path("search", SearchView.as_view()),
]
