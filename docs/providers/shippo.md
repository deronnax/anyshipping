# Shippo adapter (`shippo://`) — EXPERIMENTAL, fixture-only

Status: **experimental, not production-ready** (`ShippoBackend.experimental = True`). It exists to validate
the abstraction against a purchase API shaped differently from EasyPost. It is tested only against
synthetic fixtures. It has never been run against Shippo.

## Sources (checked 2026-12-10)

- Docs:
  - <https://docs.goshippo.com/docs/guides_general/generate_shipping_label/>;
  - authentication guide;
  - rate-limit and HTTP-status pages;
  - refunding labels;
  - first ~40k characters of `https://docs.goshippo.com/spec/shippoapi/public-api.yaml`.
- Official SDK `shippo` 3.9.0 (MIT), generated models read for field names and enums:
  - `TransactionStatusEnum`, `WeightUnitEnum`, `DistanceUnitEnum`, `ResponseMessage`, `Rate`,
    `Transaction`, `Refund.RefundStatus`, `ShipmentCreateRequest`, `ParcelCreateRequest`,
    `TransactionCreateRequest`, `LabelFileTypeEnum`;
  - the `SHIPPO-API-VERSION` header.

## Facts used

- Base URL `https://api.goshippo.com`.
- Headers:
  - `Authorization: ShippoToken <token>`; tokens start with `shippo_test_` or `shippo_live_`
    (<https://docs.goshippo.com/guides/authentication>). The prefix must match the DSN mode: otherwise the
    client is refused at construction (`ConfigurationError(code="credential_mode_mismatch")`), before any
    request;
  - `SHIPPO-API-VERSION: 2018-02-08` (spec `info.version`).
- Objects carry `"test": true|false`, checked against the DSN mode.
- `POST /shipments/` with `address_from`, `address_to`, `parcels[]` and `async: false`:
  - parcel `length`, `width`, `height`, `distance_unit`, `weight` and `mass_unit` are **required strings**;
  - units include `g` and `mm`, so canonical units are sent unchanged and no conversion happens;
  - the response has `object_id`, `status` (`WAITING|QUEUED|SUCCESS|ERROR`), `rates[]` and `messages[]`
    (`source`, `code`, `text`).
- Rate fields: `object_id`, `amount` (string), `currency`, `provider`, `servicelevel{name, token}`,
  `estimated_days`, `arrives_by`, `messages`.
- `POST /transactions/` with `{"rate": <rate id>, "async": false, "metadata": <idempotency_key>}`:
  - `metadata` is documented on the Transaction object as "a string of up to 100 characters"; a longer
    `idempotency_key` raises `InvalidRequest(code="idempotency_key_too_long")` before any request;
  - `status`: `WAITING|QUEUED|SUCCESS|ERROR|REFUNDED|REFUNDPENDING|REFUNDREJECTED`;
  - other fields used: `label_url`, `label_file_type`, `tracking_number`, `commercial_invoice_url`, `rate`,
    `messages`.
- `GET /transactions/{id}`. Each call returns a new `label_url`; it works only if the transaction is less than
  one year old.
- `POST /refunds/` with `{"transaction": id, "async": false}`:
  - status `QUEUED|PENDING|SUCCESS|ERROR`;
  - pending can take up to 14 days; requests must be made within 90 days.
- No idempotency mechanism found (no `Idempotency-Key` header): two purchase calls for the same intent can
  buy two labels. The host must reserve each intent before purchasing (README, "Idempotency is the host's
  job"); the key in `metadata` only lets a label be traced back to its intent.
  429 limits are documented per minute, but no `Retry-After` header is
  documented.

## Mapping

- Quote:
  - `quote_id` = rate `object_id`;
  - `upstream_context` = `{shipment_id, rate_id}`;
  - `service` = `servicelevel.name` and `service_code` = `servicelevel.token`;
  - `carrier` = `provider`;
  - shipment `status=ERROR` raises `ProviderRejectedRequest`; any other non-`SUCCESS` status raises
    `ProviderProtocolError`.
- Purchase (transaction):
  - `SUCCESS` with a label → `PURCHASED`; `SUCCESS` without a label → `UNKNOWN_OUTCOME`;
  - `QUEUED`/`WAITING` → `PENDING` (reconcile with `get_purchase`);
  - `ERROR` → `FAILED`, with messages as warnings;
  - refund states → `PURCHASED` plus an info warning;
  - an unknown status → `UNKNOWN_OUTCOME`;
  - a transaction `rate` that differs from the selected quote → `UNKNOWN_OUTCOME`.
- `ProviderRef.resource = "transaction"`.
- Ambiguous purchase failure raises `PurchaseOutcomeUnknown`. After a timeout or a 5xx the transaction id is
  unknown and no verified lookup-by-rate is used, so `reconciliation_ref` is `None` and this requires
  **manual review**. When a 2xx answer cannot be mapped but carries an `object_id`, `reconciliation_ref`
  points at that transaction.
- Refund: `QUEUED`/`PENDING` → `PENDING`, `SUCCESS` → `APPROVED`, `ERROR` → `REJECTED`, else `UNKNOWN`.
  The answer's `transaction` must be the refunded transaction; otherwise `OperationOutcomeUnknown`
  (`unexpected_shape`), never a status attributed to the wrong label.
- Errors: 401 → auth; 403 → permission; 429 → rate limited; other 4xx → rejected. `detail` and field lists
  become `issues`.

## Unsupported (raises, never simulated)

- Customs declarations: Shippo requires creating a separate customs declaration object first. This raises
  `UnsupportedOperation`.
- Multi-parcel.
- Pickup.
- Address validation.
- Document download.

## Before promoting it out of "experimental"

1. Validate request and response shapes against a Shippo test token in a sanctioned sandbox.
2. Confirm the 400/422 error body shape.
3. Confirm `servicelevel` on shipment rates.
4. Decide on a reconciliation lookup for ambiguous purchases.
5. Implement customs declarations.
