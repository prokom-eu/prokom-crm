from django.urls import path

from apps.cases.api.change_views import (
    CaseAnswerView,
    CaseClosingView,
    CaseNextStepView,
    CaseOwnerView,
    CaseReopeningView,
    CaseStageView,
    CaseTakingView,
)
from apps.cases.api.saved_views import SavedViewsView, SavedViewView
from apps.cases.api.views import (
    CaseChoicesView,
    CaseOwnersView,
    CaseSearchView,
    CasesView,
    CaseView,
)

urlpatterns = [
    path("cases", CasesView.as_view()),
    path("cases/search", CaseSearchView.as_view()),
    path("cases/choices", CaseChoicesView.as_view()),
    path("cases/owners", CaseOwnersView.as_view()),
    path("cases/views", SavedViewsView.as_view()),
    path("cases/views/<uuid:pk>", SavedViewView.as_view()),
    path("cases/<uuid:pk>", CaseView.as_view()),
    path("cases/<uuid:pk>/take", CaseTakingView.as_view()),
    path("cases/<uuid:pk>/owner", CaseOwnerView.as_view()),
    path("cases/<uuid:pk>/stage", CaseStageView.as_view()),
    path("cases/<uuid:pk>/next-step", CaseNextStepView.as_view()),
    path("cases/<uuid:pk>/answer", CaseAnswerView.as_view()),
    path("cases/<uuid:pk>/close", CaseClosingView.as_view()),
    path("cases/<uuid:pk>/reopen", CaseReopeningView.as_view()),
]
