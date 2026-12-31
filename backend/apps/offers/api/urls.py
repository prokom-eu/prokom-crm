from django.urls import path

from apps.offers.api.views import (
    OfferPreviewView,
    OfferSearchView,
    OffersView,
    OfferVersionView,
    OfferView,
)

urlpatterns = [
    path("offers", OffersView.as_view()),
    path("offers/search", OfferSearchView.as_view()),
    path("offers/<uuid:pk>", OfferView.as_view()),
    path("offers/<uuid:pk>/preview", OfferPreviewView.as_view()),
    path("offers/<uuid:pk>/versions/<int:number>", OfferVersionView.as_view()),
]
