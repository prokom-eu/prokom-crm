from django.urls import path

from apps.offers.api.approval_views import (
    AnswerDueView,
    ApprovalAskingView,
    ApprovalOpeningView,
    ApprovalWithdrawingView,
    ApprovingAndSendingView,
    ApprovingView,
    DeputiesView,
    DeputyDecisionsView,
    DeputyEndingView,
    ReturningView,
    SentWithoutOwnerView,
    UnapprovedSeenView,
    UnapprovedSendingView,
)
from apps.offers.api.change_views import (
    OfferAcceptingView,
    OfferCopyingView,
    OfferRejectingView,
    OfferSendingView,
    OfferVersionsView,
)
from apps.offers.api.pdf_views import OfferDraftPdfView, OfferPdfView
from apps.offers.api.team_views import (
    OfferCommentsView,
    OfferHandingOverView,
    OfferJoiningView,
    OfferLineRemovingView,
    OfferLinesView,
    OfferTakingView,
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
    path("offers/deputies", DeputiesView.as_view()),
    path("offers/deputies/<uuid:pk>/end", DeputyEndingView.as_view()),
    path("offers/deputies/decisions", DeputyDecisionsView.as_view()),
    path("offers/sent-without-owner", SentWithoutOwnerView.as_view()),
    path("offers/<uuid:pk>", OfferView.as_view()),
    path("offers/<uuid:pk>/preview", OfferPreviewView.as_view()),
    path("offers/<uuid:pk>/lines", OfferLinesView.as_view()),
    path("offers/<uuid:pk>/lines/remove", OfferLineRemovingView.as_view()),
    path("offers/<uuid:pk>/take", OfferTakingView.as_view()),
    path("offers/<uuid:pk>/join", OfferJoiningView.as_view()),
    path("offers/<uuid:pk>/hand-over", OfferHandingOverView.as_view()),
    path("offers/<uuid:pk>/comments", OfferCommentsView.as_view()),
    path("offers/<uuid:pk>/approval", ApprovalAskingView.as_view()),
    path("offers/<uuid:pk>/approval/withdraw", ApprovalWithdrawingView.as_view()),
    path("offers/<uuid:pk>/approval/approve", ApprovingView.as_view()),
    path("offers/<uuid:pk>/approval/send", ApprovingAndSendingView.as_view()),
    path("offers/<uuid:pk>/approval/return", ReturningView.as_view()),
    path("offers/<uuid:pk>/approval/opened", ApprovalOpeningView.as_view()),
    path("offers/<uuid:pk>/answer-due", AnswerDueView.as_view()),
    path("offers/<uuid:pk>/sent-without-owner", UnapprovedSendingView.as_view()),
    path("offers/<uuid:pk>/sent-without-owner/seen", UnapprovedSeenView.as_view()),
    path("offers/<uuid:pk>/sent", OfferSendingView.as_view()),
    path("offers/<uuid:pk>/accept", OfferAcceptingView.as_view()),
    path("offers/<uuid:pk>/reject", OfferRejectingView.as_view()),
    path("offers/<uuid:pk>/copy", OfferCopyingView.as_view()),
    path("offers/<uuid:pk>/versions", OfferVersionsView.as_view()),
    path("offers/<uuid:pk>/versions/<int:number>", OfferVersionView.as_view()),
    path("offers/<uuid:pk>/versions/<int:number>/pdf", OfferPdfView.as_view()),
    path("offers/<uuid:pk>/versions/<int:number>/draft-pdf", OfferDraftPdfView.as_view()),
]
