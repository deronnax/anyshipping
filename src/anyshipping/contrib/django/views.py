"""Ready-made view for inbound tracking webhooks.

Include :mod:`anyshipping.contrib.django.urls` in the URLconf, then connect a receiver to
:data:`~anyshipping.contrib.django.signals.tracking_update`. The view authenticates each request
before parsing its body; storing and deduplicating updates stay in the receivers.
"""

from __future__ import annotations

import logging

from django.http import Http404, HttpRequest, HttpResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from anyshipping.client import TrackingClient
from anyshipping.contrib.django.connections import get_tracking_client
from anyshipping.contrib.django.signals import tracking_update
from anyshipping.enums import Operation
from anyshipping.errors import ConfigurationError, ProviderProtocolError, WebhookAuthenticationError

__all__ = ["TrackingWebhookView"]

logger = logging.getLogger("anyshipping.contrib.django")


@method_decorator(csrf_exempt, name="dispatch")
class TrackingWebhookView(View):
    """Receive the webhooks of the ``TRACKING_BACKENDS`` entry named by the ``alias`` URL argument.

    Responses:

    * ``HEAD``: 200 with no body (Ship24 validates a webhook URL this way);
    * ``POST``: 204 once every update has been sent with
      :data:`~anyshipping.contrib.django.signals.tracking_update`, 401 when authentication fails
      and 400 when the authenticated body cannot be parsed;
    * 404 for an unknown alias or a backend that does not receive webhooks;
    * 503, with an error logged, when updates arrive while no receiver is connected: they are not
      acknowledged, so the provider sends them again later instead of losing them.
    """

    http_method_names = ["head", "post"]  # noqa: RUF012 - Django's own attribute

    def _client(self, alias: str) -> TrackingClient:
        try:
            client = get_tracking_client(alias)
        except ConfigurationError as exc:
            if exc.code == "unknown_alias":
                raise Http404 from None
            raise
        if not client.capabilities.supports(Operation.WEBHOOK_VERIFICATION):
            client.close()
            raise Http404
        return client

    def head(self, request: HttpRequest, alias: str) -> HttpResponse:
        self._client(alias).close()
        return HttpResponse()

    def post(self, request: HttpRequest, alias: str) -> HttpResponse:
        with self._client(alias) as client:
            try:
                updates = client.receive_webhook(request.headers, request.body)
            except WebhookAuthenticationError as exc:
                logger.warning("tracking webhook rejected for alias %r (%s)", alias, exc.code)
                return HttpResponse(status=401)
            except ProviderProtocolError as exc:
                logger.warning("unreadable tracking webhook for alias %r (%s)", alias, exc.code)
                return HttpResponse(status=400)
        sender = type(self)
        if updates and not tracking_update.has_listeners(sender):
            logger.error(
                "tracking webhook for alias %r not acknowledged: no receiver is connected to "
                "anyshipping.contrib.django.signals.tracking_update",
                alias,
            )
            return HttpResponse(status=503)
        for update in updates:
            tracking_update.send(sender=sender, alias=alias, update=update)
        return HttpResponse(status=204)
