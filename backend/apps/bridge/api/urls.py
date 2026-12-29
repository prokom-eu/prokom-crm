from django.urls import path

from apps.bridge.api.views import ClientsView, ClientTokenView

urlpatterns = [
    path("clients", ClientsView.as_view()),
    path("clients/<uuid:pk>/token", ClientTokenView.as_view()),
]
