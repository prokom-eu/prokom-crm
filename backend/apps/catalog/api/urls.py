from django.urls import path

from apps.catalog.api.product_views import (
    ImportView,
    ProductsView,
    ProductView,
    PurchasePricesView,
)
from apps.catalog.api.service_views import (
    BundlesView,
    BundleView,
    ServiceRatesView,
    ServicesView,
    ServiceView,
)

urlpatterns = [
    path("catalog/products", ProductsView.as_view()),
    path("catalog/products/<uuid:pk>", ProductView.as_view()),
    path("catalog/products/<uuid:pk>/prices", PurchasePricesView.as_view()),
    path("catalog/imports", ImportView.as_view()),
    path("catalog/services", ServicesView.as_view()),
    path("catalog/services/<uuid:pk>", ServiceView.as_view()),
    path("catalog/services/<uuid:pk>/rates", ServiceRatesView.as_view()),
    path("catalog/bundles", BundlesView.as_view()),
    path("catalog/bundles/<uuid:pk>", BundleView.as_view()),
]
