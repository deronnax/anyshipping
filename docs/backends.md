# Backends and capabilities

Static capabilities say what an adapter *implements*, never what a given shipment is eligible for.

| Backend | quote | purchase | get_purchase | refund | customs | multi-parcel | documents | async |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `fake` | yes | yes | yes | yes | accepted | no | inline test artifact | native |
| `easypost` | yes | yes | yes | yes | yes | no | URL locators | native |
| `shippo` (experimental) | yes | yes (may be `PENDING`) | yes | yes | no | no | URL locators | native |

| Tracking backend | status by tracker id | by tracking number | register tracker | webhooks | async |
| --- | --- | --- | --- | --- | --- |
| `fake` | yes | yes | no | no | native |
| `ship24` | yes | yes | no (paid quota) | inbound, authenticated | native (webhooks: no I/O) |

Provider details, sources and assumptions:
- [EasyPost](providers/easypost.md);
- [Shippo](providers/shippo.md);
- [Ship24](providers/ship24.md).

A client exposes the backend's declarations as `client.capabilities` and `client.async_support`. An
operation the backend does not implement raises `UnsupportedOperation`; it is never simulated.
