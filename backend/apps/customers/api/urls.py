from django.urls import path

from apps.customers.api.duplicate_views import (
    DismissDuplicateView,
    DuplicatesView,
    MergeIntoView,
    MergeView,
)
from apps.customers.api.people_views import (
    AddressView,
    ConsentView,
    CustomerAddressesView,
    CustomerPeopleView,
    PersonConsentsView,
    PersonView,
    RemovedAddressView,
)
from apps.customers.api.views import (
    CustomerArchiveView,
    CustomerCallsView,
    CustomerOwnerView,
    CustomerSearchView,
    CustomersView,
    CustomerTimelineView,
    CustomerView,
    PossibleOwnersView,
)

urlpatterns = [
    path("customers", CustomersView.as_view()),
    path("customers/search", CustomerSearchView.as_view()),
    path("customers/owners", PossibleOwnersView.as_view()),
    path("customers/duplicates", DuplicatesView.as_view()),
    path("customers/duplicates/<uuid:pk>/dismiss", DismissDuplicateView.as_view()),
    path("customers/merges/<uuid:pk>", MergeView.as_view()),
    path("customers/people/<uuid:pk>", PersonView.as_view()),
    path("customers/people/<uuid:pk>/consents", PersonConsentsView.as_view()),
    path("customers/addresses/<uuid:pk>", AddressView.as_view()),
    path("customers/addresses/<uuid:pk>/remove", RemovedAddressView.as_view()),
    path("customers/consents/<uuid:pk>", ConsentView.as_view()),
    path("customers/<uuid:pk>", CustomerView.as_view()),
    path("customers/<uuid:pk>/owner", CustomerOwnerView.as_view()),
    path("customers/<uuid:pk>/archive", CustomerArchiveView.as_view()),
    path("customers/<uuid:pk>/people", CustomerPeopleView.as_view()),
    path("customers/<uuid:pk>/addresses", CustomerAddressesView.as_view()),
    path("customers/<uuid:pk>/calls", CustomerCallsView.as_view()),
    path("customers/<uuid:pk>/timeline", CustomerTimelineView.as_view()),
    path("customers/<uuid:pk>/merge", MergeIntoView.as_view()),
]
