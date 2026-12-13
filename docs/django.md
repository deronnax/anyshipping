# Django

## Settings

```python
INSTALLED_APPS = [..., "anyshipping.contrib.django"]      # registers system checks only

SHIPPING_BACKENDS = {
    "default": {"DSN": "fake://default"},
    "sandbox": {
        "DSN": "easypost://warehouse?mode=test",
        "OPTIONS": {"api_key": env("EASYPOST_TEST_API_KEY")},   # env(): your own helper
        "QUOTE_MAX_AGE_SECONDS": 900,
    },
}
TRACKING_BACKENDS = {
    "default": {"DSN": "ship24://observability?mode=live", "ALLOW_LIVE": True,
                "OPTIONS": {"api_key": env("SHIP24_API_KEY"),
                            "webhook_secrets": [env("SHIP24_WEBHOOK_SECRET")]}},
}
ANYSHIPPING_SHIPPING_ALLOWLIST = ["fake", "easypost"]   # optional
```

## Clients

```python
from anyshipping.contrib.django import get_shipping_client

with get_shipping_client("sandbox") as client:             # sync view / management command
    result = client.quote(request)

async with get_shipping_client("sandbox") as client:       # async view
    result = await client.aquote(request)
```

- Settings are read on every call, with no global cache, so `override_settings` works.
- Each call returns a new client that owns its HTTP resources. Do not share a client across threads or
  event loops.

## System checks

Checks `anyshipping.E001`–`E008` validate settings, DSNs, backend names and live authorization. They make no
network call and never print OPTIONS.

## Django Tasks (Django >= 6.0)

`anyshipping.contrib.django.tasks` provides two read-only tasks, `refresh_tracking` and
`reconcile_purchase`. They take and return JSON:

```python
from anyshipping.contrib.django.tasks import refresh_tracking
result = refresh_tracking.enqueue("default", tracking_ref.model_dump(mode="json"))
```

Django Tasks gives background execution only:
- configure a production task backend yourself; Django ships no worker;
- it does not schedule periodic refreshes (use your scheduler);
- it does not handle webhooks.

There is intentionally no purchase task. See
[ADR 0002](adr/0002-sync-async-and-django-tasks.md).

## Webhooks

`anyshipping.contrib.django.urls` provides a ready-made view for inbound tracking webhooks. It authenticates
each request, then sends one `tracking_update` signal per update; your receivers store them. See
[Tracking webhooks](webhooks.md).
