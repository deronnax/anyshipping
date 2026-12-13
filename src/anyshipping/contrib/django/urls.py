"""URLconf for inbound webhooks.

Include it under a prefix of your choice::

    urlpatterns = [
        path("anyshipping/", include("anyshipping.contrib.django.urls")),
    ]

The webhook URL of the ``TRACKING_BACKENDS`` entry ``alias`` is then
``/anyshipping/tracking/<alias>/``, named ``anyshipping:tracking_webhook``.
"""

from __future__ import annotations

from django.urls import path

from anyshipping.contrib.django.views import TrackingWebhookView

__all__ = ["app_name", "urlpatterns"]

app_name = "anyshipping"
urlpatterns = [
    path("tracking/<str:alias>/", TrackingWebhookView.as_view(), name="tracking_webhook"),
]
