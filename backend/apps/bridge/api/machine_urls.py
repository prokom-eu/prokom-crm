from django.urls import path

from apps.bridge.api.machine_views import BatchesView

urlpatterns = [path("batches", BatchesView.as_view())]
