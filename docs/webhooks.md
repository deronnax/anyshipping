# Tracking webhooks (Ship24)

Ship24 can push tracking updates to your application instead of waiting to be polled. anyshipping
authenticates each request before parsing its body and turns it into `TrackingUpdate` objects; storing them
stays in your code.

## Django

The Django integration ships a view, a URLconf and a signal.

1. Configure the tracking account with its webhook secret (see [Django](django.md#settings)):

   ```python
   TRACKING_BACKENDS = {
       "default": {"DSN": "ship24://observability?mode=live", "ALLOW_LIVE": True,
                   "OPTIONS": {"api_key": env("SHIP24_API_KEY"),
                               "webhook_secrets": [env("SHIP24_WEBHOOK_SECRET")]}},
   }
   ```

2. Include the URLconf:

   ```python
   # urls.py
   from django.urls import include, path

   urlpatterns = [
       ...,
       path("anyshipping/", include("anyshipping.contrib.django.urls")),
   ]
   ```

   The webhook URL of the `default` alias is then `https://<your host>/anyshipping/tracking/default/`
   (`reverse("anyshipping:tracking_webhook", kwargs={"alias": "default"})`). Enter it in the Ship24
   dashboard.

3. Connect a receiver to the `tracking_update` signal, for example in your app's `AppConfig.ready()`:

   ```python
   from django.dispatch import receiver

   from anyshipping.contrib.django.signals import tracking_update


   @receiver(tracking_update)
   def store_tracking_update(sender, alias, update, **kwargs):
       ...  # your code: idempotent, see below
   ```

The view, `TrackingWebhookView`, answers:

| Request | Response |
| --- | --- |
| `HEAD` (Ship24 validates the URL this way) | 200, no body |
| `POST`, authenticated and parsed | 204, after one `tracking_update` signal per update |
| `POST`, missing or wrong `Authorization` header | 401; the body is not parsed |
| `POST`, authenticated but unreadable body | 400 |
| unknown alias, or a backend that does not receive webhooks | 404 |
| `POST` with updates while no receiver is connected | 503 and an error log: the updates are not acknowledged, so Ship24 sends them again once a receiver is connected |

An exception raised by a receiver is not caught: Django answers 500 and Ship24 delivers the whole message
again later, including the updates other receivers already handled.

Django refuses request bodies larger than `DATA_UPLOAD_MAX_MEMORY_SIZE` (2.5 MB by default). A Ship24 message
carries one tracking by default; if Ship24 support enables grouping, raise that setting to the adapter's
`max_webhook_bytes` (5 MB by default).

## Handling updates

Ship24 expects a 2xx response within 15 seconds and retries failed deliveries up to 20 times. A message can
arrive twice or out of order and carries only new events, so:
- deduplicate on `event_id` (and `message_id`);
- compare event timestamps with the stored ones before changing a status;
- treat `status=None` as "not stated", never as `UNKNOWN`.

Keep receivers fast: if storing an update takes long, enqueue it (for example with Django Tasks) and return.

During a secret rotation, list both secrets in `webhook_secrets` for 7 days.

## Without Django

In another framework, pass the request headers and raw body to `TrackingClient.receive_webhook`. It checks
the `Authorization` header first, raises `WebhookAuthenticationError` without parsing an unauthenticated
body, and raises `ProviderProtocolError` for an unreadable one. It performs no I/O, so it is safe to call
from async code.

```python
with TrackingClient.from_dsn("ship24://observability?mode=live", allow_live=True,
                             options=ship24_options) as client:
    updates = client.receive_webhook(headers, body)
```

Answer 200 to Ship24's `HEAD` validation request, 401 and 400 for the errors above, and a 2xx once the
updates are stored.

See the [Ship24 adapter notes](providers/ship24.md) for the payload mapping and its assumptions.
