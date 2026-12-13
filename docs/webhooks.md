# Tracking webhooks (Ship24)

anyshipping authenticates and parses; the view, storage and deduplication stay in your code.
`receive_webhook` checks the `Authorization` header first and never parses an unauthenticated body. Ship24
probes the URL with a `HEAD` request and saves it only if the answer is `200 OK` with no body; notifications
then arrive by `POST`.

A Django view (configure `TRACKING_BACKENDS` as shown in [Django](django.md#settings)):

```python
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from anyshipping import ProviderProtocolError, WebhookAuthenticationError
from anyshipping.contrib.django import get_tracking_client


@csrf_exempt
@require_http_methods(["HEAD", "POST"])
def ship24_webhook(request):
    if request.method == "HEAD":
        return HttpResponse()                     # URL validation by Ship24: 200, no body
    with get_tracking_client("default") as client:
        try:
            updates = client.receive_webhook(request.headers, request.body)
        except WebhookAuthenticationError:
            return HttpResponse(status=401)
        except ProviderProtocolError:
            return HttpResponse(status=400)       # log it; Ship24 can resend later
    for update in updates:
        store_tracking_update(update)             # your code: idempotent, see below
    return HttpResponse(status=204)
```

Ship24 expects a 2xx response within 15 seconds and retries failed deliveries up to 20 times. A message can
arrive twice or out of order and carries only new events, so:
- deduplicate on `event_id` (and `message_id`);
- compare event timestamps with the stored ones before changing a status;
- treat `status=None` as "not stated", never as `UNKNOWN`.

During a secret rotation, list both secrets in `webhook_secrets` for 7 days.

See the [Ship24 adapter notes](providers/ship24.md) for the payload mapping and its assumptions.
