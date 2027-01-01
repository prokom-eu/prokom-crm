from django.urls import path

from apps.offers.api.public_views import PublicOfferView

urlpatterns = [path("offer", PublicOfferView.as_view())]
