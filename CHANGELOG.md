# Changelog

All notable changes are listed here. Versions follow [PEP 440](https://peps.python.org/pep-0440/).
The project is pre-alpha: public APIs may change between releases.

## 0.1.0a3 (2026-12-13)

A ready-made Django view for tracking webhooks, a documentation site, and more fixes around paid
operations whose outcome is unclear.

### Fixed

- EasyPost: the documented error codes saying a purchase is under way, already done or lost by the carrier
  (`SHIPMENT.PURCHASE.IN_PROGRESS`, `SHIPMENT.POSTAGE.EXISTS`, `SHIPMENT.POSTAGE.NO_RESPONSE`,
  `SHIPMENT.POSTAGE.TIMED_OUT`) raise `PurchaseOutcomeUnknown` with the shipment reference instead of a
  definitive rejection. `REFUND.NO_RESPONSE` does the same for refunds.
- The credential mode is now checked before anything paid is sent, not only on responses. Shippo refuses a
  token whose documented prefix (`shippo_test_` / `shippo_live_`) does not match the DSN mode when the
  client is built (`ConfigurationError(code="credential_mode_mismatch")`). EasyPost, which documents no
  key format, reads the shipment (`GET /shipments/{id}`) and checks its `mode` before every purchase and
  refund.
- A refund answer is matched to the requested label (EasyPost shipment `id`, Shippo `transaction`). An
  answer about another object raises `OperationOutcomeUnknown` instead of reporting its status for the
  requested one.
- Sync transport: the total deadline is also checked when the response headers arrive and at the end of the
  body, so a late answer (slow headers, empty body) is no longer accepted past `total_timeout`. For a
  mutation it is an unknown outcome, as in async mode.
- EasyPost: a rate carrying landed cost (duties and taxes, with a guarantee activated at purchase) is
  skipped with a `landed_cost_unsupported` diagnostic. Its total left out duties and taxes the library cannot
  represent, so it could have been approved for less than its cost.
- Karrio conversion with `commodity_values="line_total"`: the value split is checked with exact arithmetic
  (1 / 6 was accepted), and a line weight that does not divide into whole grams per unit is refused instead
  of being rounded up per unit (300 items weighing 100 g in total became 300 g).
- The Ship24 Django webhook view shown in the 0.1.0a2 README used `@require_POST`, so Ship24's `HEAD` URL
  validation failed and the URL could not be saved. It is replaced by the ready-made view (see Added),
  which answers `HEAD` with `200`.

### Changed

- The repository moved to <https://github.com/deronnax/anyshipping> (the old URL redirects) and the
  documentation to <https://anyshipping.readthedocs.io/>.
- Shippo: the `idempotency_key` is sent as the transaction `metadata` so a label can be traced back to its
  intent; a key longer than the documented 100 characters raises `InvalidRequest` before any request.
- New "Idempotency and reconciliation" page: idempotency is the host's job. Providers do not deduplicate
  purchases, so the host must reserve each intent durably and atomically before the paid call.
- The README is now a short overview (install, quickstart, supported operations) that links to the
  documentation site. Its other sections moved there.

### Added

- Django: a ready-made view for inbound tracking webhooks. Include `anyshipping.contrib.django.urls` and
  connect a receiver to `anyshipping.contrib.django.signals.tracking_update`, sent once per update after
  the request is authenticated. Updates that arrive while no receiver is connected are not acknowledged
  (503), so the provider sends them again instead of them being lost.
- Documentation site, built with Sphinx and published on Read the Docs: user guide, provider notes, design
  records and an API reference generated from the docstrings. CI builds it with warnings as errors.

## 0.1.0a2 (2026-12-12)

Fixes from a full code audit. The first one matters for anyone purchasing labels.

### Fixed

- A purchase or refund whose answer arrives but cannot be read or mapped (malformed or oversized body,
  undecodable content encoding, unexpected data) now raises `PurchaseOutcomeUnknown` /
  `OperationOutcomeUnknown` with a reconciliation reference, instead of an error that looked like a
  failure and could lead a host to buy twice.
- `customs_from_karrio` / `request_from_karrio` with `commodity_values="line_total"` now refuse a line
  total that does not divide exactly by the quantity. It used to produce a rounded unit value, so the
  declared total changed (10.00 for 3 items was declared as 9.999…).
- Sync mode now enforces `total_timeout` while a response body is being read; a slowly streamed body
  could keep an operation running well past it.
- Errors that escaped as raw exceptions are now typed: a `Retry-After` header made of a non-ASCII digit
  (`ValueError`) and a Ship24 webhook carrying identifiers the models reject (Pydantic `ValidationError`,
  now `ProviderProtocolError(code="invalid_webhook_data")`).
- The `fake` backend now rejects buying a shipment that is already purchased (`already_purchased`), like
  real providers. It used to accept a second purchase through another quote and overwrite the first one.
- `ShipmentRequest.metadata` and `RateQuote.upstream_context` are now read-only like the rest of these
  frozen models, which also makes requests and quotes hashable.

### Changed

- Installed backend entry points are read once per process instead of on every client construction
  (Django builds a client per request). Restart the process after installing a plugin.
- Ship24: HTTP 422 now raises `ProviderRejectedRequest` instead of `ProviderPermissionError`; only 403
  (documented as `quota_limit_reached`) is a permission error.
- The `User-Agent` header now carries the package version (`anyshipping/0.1.0a2`).

## 0.1.0a1 (2026-12-11)

First public alpha release.

### Added

- Typed domain models: Pydantic v2, `Decimal` money, grams and millimetres, ISO country and currency codes.
- DSN-configured shipping and tracking accounts, with entry-point plugin registries and allowlists.
- Sync and native async facades (`quote`/`aquote`, `purchase`/`apurchase`, `get_status`/`aget_status`, …)
  with quote binding, expiry, idempotency keys and live-mode authorization.
- Backends:
  - `fake` shipping and tracking;
  - `easypost`, validated against EasyPost test mode;
  - `shippo`, experimental and fixture-only;
  - `ship24` tracking, read-only, plus authenticated inbound webhooks.
- Karrio migration converters (`anyshipping.compat.karrio`).
- Optional Django integration: settings, system checks, Django 6 Tasks for tracking refresh and purchase
  reconciliation.
- Public conformance suite for plugin authors (`anyshipping.testing.contracts`).
