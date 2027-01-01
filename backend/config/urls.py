from django.urls import include, path

urlpatterns = [
    path("api/v1/", include("core.api.urls")),
    path("api/v1/bridge/", include("apps.bridge.api.urls")),
    path("api/v1/", include("apps.customers.api.urls")),
    path("api/v1/", include("apps.catalog.api.urls")),
    path("api/v1/", include("apps.cases.api.urls")),
    path("api/v1/", include("apps.tasks.api.urls")),
    path("api/v1/", include("apps.capture.api.urls")),
    path("api/v1/", include("apps.today.api.urls")),
    path("api/v1/", include("apps.offers.api.urls")),
    # Customers with a link and without an account (core/api/public_endpoints.py).
    path("api/public/v1/", include("apps.offers.api.public_urls")),
    # Programs come in here, people never do (core/api/machines.py).
    path("api/bridge/v1/", include("apps.bridge.api.machine_urls")),
]
