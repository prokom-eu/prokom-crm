from django.urls import path

from apps.tasks.api.views import (
    CaseCommentsView,
    CaseWorkView,
    MyWorkView,
    PromiseKeptView,
    PromisesView,
    TaskDoneView,
    TasksView,
    TaskView,
)

urlpatterns = [
    path("tasks", TasksView.as_view()),
    path("tasks/mine", MyWorkView.as_view()),
    path("tasks/<uuid:pk>", TaskView.as_view()),
    path("tasks/<uuid:pk>/done", TaskDoneView.as_view()),
    path("tasks/cases/<uuid:pk>", CaseWorkView.as_view()),
    path("tasks/cases/<uuid:pk>/comments", CaseCommentsView.as_view()),
    path("promises", PromisesView.as_view()),
    path("promises/<uuid:pk>/kept", PromiseKeptView.as_view()),
]
