from django.urls import path

from apps.today.api.views import CompanyDayView, DayOfPersonView, MyDayView, PeopleOfDayView

urlpatterns = [
    path("today", MyDayView.as_view()),
    path("today/company", CompanyDayView.as_view()),
    path("today/people", PeopleOfDayView.as_view()),
    path("today/people/<uuid:pk>", DayOfPersonView.as_view()),
]
