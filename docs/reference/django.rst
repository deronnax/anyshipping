Django integration
==================

See :doc:`/django` for settings and usage.

.. automodule:: anyshipping.contrib.django

.. automodule:: anyshipping.contrib.django.connections
   :members:

.. automodule:: anyshipping.contrib.django.checks
   :members:

Webhooks
--------

See :doc:`/webhooks` for setup.

.. automodule:: anyshipping.contrib.django.urls

.. automodule:: anyshipping.contrib.django.views
   :members:

.. automodule:: anyshipping.contrib.django.signals
   :members:

Tasks
-----

.. automodule:: anyshipping.contrib.django.tasks

.. py:currentmodule:: anyshipping.contrib.django.tasks

.. py:data:: refresh_tracking
   :type: django.tasks.Task

   Read the current tracking snapshot (read-only; never registers a tracker).

   Enqueue it with ``refresh_tracking.enqueue(alias, ref)``: ``alias`` names an entry of
   ``TRACKING_BACKENDS`` and ``ref`` is a :class:`~anyshipping.models.TrackingRef` dumped with
   ``model_dump(mode="json")``. The task returns a :class:`~anyshipping.models.TrackingSnapshot` as
   JSON.

.. py:data:: reconcile_purchase
   :type: django.tasks.Task

   Read the current purchase state, e.g. after ``PENDING`` or an unknown outcome.

   Enqueue it with ``reconcile_purchase.enqueue(alias, ref)``: ``alias`` names an entry of
   ``SHIPPING_BACKENDS`` and ``ref`` is a :class:`~anyshipping.models.ProviderRef` dumped with
   ``model_dump(mode="json")``. The task returns a :class:`~anyshipping.models.PurchaseResult` as JSON.
