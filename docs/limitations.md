# Limitations and responsibilities

## Known limitations

- **Limited live validation.** EasyPost was validated against its test mode on 2026-12-11 (quote, purchase,
  reconciliation and refund, domestic and international). Shippo and Ship24 are tested against synthetic
  fixtures only. Open questions are listed per provider (e.g. EasyPost rate limits and fee semantics).
- **Shippo is experimental** and lacks customs. Its ambiguous purchases need manual review because no
  verified lookup exists.
- **Not implemented in v0.1:**
  - multi-parcel purchases;
  - pickups, returns, address validation, insurance, proof of delivery;
  - outbound webhooks, and inbound webhooks other than Ship24 tracking events;
  - tracker registration;
  - document download for built-in adapters;
  - tax identifiers;
  - FX conversion.
- **Country codes:** only the 249 officially assigned ISO 3166-1 alpha-2 codes are accepted, so `XK` is
  rejected. Currency codes use an ISO 4217 snapshot (2026-12-09).
- **Charges:** `charged` stays `None` unless a provider reports it reliably; EasyPost and Shippo do not here.
  Taxes and duties are never inferred.

## Responsibilities, compliance and privacy

The host application owns:
- user authorization and the legality of each shipment;
- customs, sanctions, export-control and dangerous-goods compliance;
- billing, persistence and idempotency records, orchestration and scheduling;
- operational review.

A quote is not a legal clearance, and unknown eligibility is not approval. anyshipping never fabricates
contact details, customs data or addresses, and never selects a provider to get around mandatory
requirements.

Only the fields each provider needs are sent. Using a real provider requires proper authorization and
data-protection arrangements with that provider. Label URLs are private: do not expose them to unrelated
users. This library is not compliance advice.

Not affiliated with EasyPost, Shippo, Ship24 or Karrio.
