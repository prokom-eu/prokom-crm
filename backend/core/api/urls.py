from django.urls import include, path

from core.api.views import HealthView

urlpatterns = [
    path("health", HealthView.as_view(), name="health"),
    path("auth/", include("core.auth.api.urls")),
]
