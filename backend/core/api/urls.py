from django.urls import include, path

from core.api.views import HealthView
from core.modules.api.views import MenuView

urlpatterns = [
    path("health", HealthView.as_view(), name="health"),
    path("auth/", include("core.auth.api.urls")),
    path("menu", MenuView.as_view()),
]
