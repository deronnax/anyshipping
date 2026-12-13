"""Django signals sent by anyshipping."""

from __future__ import annotations

from django.dispatch import Signal

__all__ = ["tracking_update"]

#: Sent by :class:`~anyshipping.contrib.django.views.TrackingWebhookView` once per
#: :class:`~anyshipping.models.TrackingUpdate` of an authenticated webhook request, with the
#: keyword arguments ``alias`` (the ``TRACKING_BACKENDS`` entry) and ``update``.
#:
#: Receivers store the update. They must be idempotent: a provider can deliver a message twice or
#: out of order, and an exception raised by a receiver makes the view answer 500, so the provider
#: sends the whole message again, including the updates that were already handled.
tracking_update = Signal()
