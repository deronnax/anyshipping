# Quickstart

This example runs offline, with the deterministic `fake` backends. It quotes a shipment, selects a quote
explicitly, purchases it, follows its status, then quotes again with the async API.

```{include} ../README.md
:start-after: <!-- quickstart:start -->
:end-before: <!-- quickstart:end -->
```

A quote is bound to the exact request through `request.fingerprint()`, which hashes every field except
`metadata`, decimals included as written (`12.5` and `12.50` differ). Store the request as JSON
(`request.model_dump_json()`) between quoting and purchasing: rebuilding it from database columns that
normalize decimals produces another fingerprint, and the purchase is refused with `QuoteMismatch`.

Next steps:
- configure a real provider account with a [DSN](configuration.md);
- read [Idempotency and reconciliation](idempotency.md) before buying anything;
- in a Django project, see [Django](django.md).
