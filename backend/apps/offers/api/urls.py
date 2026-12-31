from django.urls import path

from apps.offers.api.change_views import (
    OfferAcceptingView,
    OfferCopyingView,
    OfferRejectingView,
    OfferSendingView,
    OfferVersionsView,
)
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
    path("offers/<uuid:pk>/sent", OfferSendingView.as_view()),
    path("offers/<uuid:pk>/accept", OfferAcceptingView.as_view()),
    path("offers/<uuid:pk>/reject", OfferRejectingView.as_view()),
    path("offers/<uuid:pk>/copy", OfferCopyingView.as_view()),
    path("offers/<uuid:pk>/versions", OfferVersionsView.as_view()),
    path("offers/<uuid:pk>/versions/<int:number>", OfferVersionView.as_view()),
]
