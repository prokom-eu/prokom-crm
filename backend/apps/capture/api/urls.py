from django.urls import path

from apps.capture.api.views import (
    DraftFinishView,
    DraftHoldersView,
    DraftHolderView,
    DraftRejectionView,
    DraftsView,
    DraftView,
    ForgottenDraftsView,
    ReminderHourView,
)

urlpatterns = [
    path("drafts", DraftsView.as_view()),
    path("drafts/holders", DraftHoldersView.as_view()),
    path("drafts/forgotten", ForgottenDraftsView.as_view()),
    path("drafts/reminder-hour", ReminderHourView.as_view()),
    path("drafts/<uuid:pk>", DraftView.as_view()),
    path("drafts/<uuid:pk>/holder", DraftHolderView.as_view()),
    path("drafts/<uuid:pk>/finish", DraftFinishView.as_view()),
    path("drafts/<uuid:pk>/reject", DraftRejectionView.as_view()),
]
