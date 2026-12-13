# Errors and lifecycles

## Errors

```text
ShippingError
  ConfigurationError            bad DSN/settings, live not authorized, unknown backend
  UnsupportedOperation          not implemented by this backend (never simulated)
  InvalidRequest                universal or documented provider requirement (.issues)
  QuoteExpired / QuoteMismatch  stale quote; quote/ref bound to another request/account/environment
  ProviderError
    ProviderAuthenticationError / ProviderPermissionError
    ProviderRejectedRequest     permanent: do not retry unchanged
    ProviderRateLimited         .retry_after
    ProviderUnavailable         transient; request known not to have had an effect (or a read)
    ProviderProtocolError       malformed/unexpected response, environment mismatch (on a purchase or
                                refund, an unreadable answer is an OperationOutcomeUnknown instead)
    OperationOutcomeUnknown     a mutation may or may not have happened (.reconciliation_ref)
      PurchaseOutcomeUnknown    reconcile with get_purchase or review manually before any new attempt
```

Exceptions carry only safe context: `provider`, `operation`, `code`, `request_id`, `retry_after`. Provider
text lives in `issues`, which may contain personal data.

The [Errors](reference/errors.rst) reference documents each class.

## Lifecycles

- quotes: `QUOTED` / `PARTIAL` / `NO_SERVICE`, plus expiry;
- purchases: `PENDING` / `PURCHASED` / `FAILED` / `UNKNOWN_OUTCOME`; a purchased label is not proof of
  pickup;
- shipments: `ShipmentStatus`; unknown codes stay `UNKNOWN`;
- refunds: `REQUESTED` / `PENDING` / `APPROVED` / `REJECTED` / `UNKNOWN`; a refund is not a guaranteed
  reversal.

## Retries

Only documented safe reads are retried (bounded, with jitter and `Retry-After`). Purchases, refunds and quote
POSTs are attempted once. There is never an automatic fallback to another provider.

[Failure semantics](architecture.md#failure-semantics) lists what each kind of failure produces.
