# anyshipping

A small, typed, provider-independent Python interface for ordinary, lawful parcel shipping: configure
provider accounts with DSN-like strings, request quotes, **explicitly** select one, purchase it once,
retrieve documents, and follow shipment status, using either **sync or async** APIs, with an optional thin
**Django** integration.

> Status: **alpha** (`0.1.0a1`); public APIs may still change. Only the EasyPost adapter has been validated
> against a provider (EasyPost test mode); see
> [Known limitations](https://django-anyshipping.readthedocs.io/en/latest/limitations.html).

- Framework-independent core: Pydantic v2 models, `Decimal` money, grams/millimetres, typed errors.
- Sync **and native async** (`quote` / `aquote`, …). Each provider is implemented once, as sans-I/O flows
  driven by `httpx.Client` or `httpx.AsyncClient`.
- Built-ins:
  - `fake` (deterministic, in-memory);
  - `easypost` (fixture-tested and validated against EasyPost test mode);
  - `shippo` (experimental, fixture-only);
  - tracking: `fake` and `ship24` (read-only).
- Plugins through standard entry points, plus a reusable conformance suite for plugin authors.
- Migration helpers for **Karrio** users
  ([guide](https://django-anyshipping.readthedocs.io/en/latest/migrating-from-karrio.html)).

**Documentation: <https://django-anyshipping.readthedocs.io/en/latest/>**

## Install

```bash
pip install anyshipping                # core: fake backends only (depends on pydantic)
pip install "anyshipping[easypost]"    # + httpx for the EasyPost adapter
pip install "anyshipping[ship24]"      # + httpx for Ship24 tracking
pip install "anyshipping[django]"      # Django >= 5.2 integration (Tasks need Django >= 6.0)
pip install "anyshipping[all]"
```

Python 3.12 to 3.15.

## Quickstart (offline, fake backend)

<!-- quickstart:start -->
```python
import asyncio
from decimal import Decimal

from anyshipping import (
    Address, CustomsNotApplicable, Dimensions, Environment, Parcel, Party,
    PurchaseOutcomeUnknown, ShipmentRequest, ShippingClient, TrackingClient, TrackingRef,
    select_quote,
)

request = ShipmentRequest(
    sender=Party(name="Example Shop", email="shop@example.invalid",
                 address=Address(country_code="FR", lines=("1 rue de l'Exemple",),
                                 city="Lyon", postal_code="69000")),
    recipient=Party(name="Ada Example",          # phone/email are optional, never invented
                    address=Address(country_code="FR", lines=("2 avenue Fictive",),
                                    city="Paris", postal_code="75000")),
    parcels=(Parcel(mass_g=1200, dimensions=Dimensions(length_mm=300, width_mm=200, height_mm=100)),),
    customs=CustomsNotApplicable(reason="domestic"),
    customer_reference="order-1001",
)

with ShippingClient.from_dsn("fake://default") as shipping:
    result = shipping.quote(request)                        # never buys anything
    for q in result.quotes:
        print(q.service, q.total.amount, q.total.currency)  # Decimal amounts
    quote = select_quote(result, service="FAKE-ECONOMY")    # explicit selection, never by price
    # Persist your purchase intent (bound to this key) BEFORE the paid call:
    try:
        purchase = shipping.purchase(request, quote, idempotency_key="order-1001-label-1")
    except PurchaseOutcomeUnknown as exc:
        if exc.reconciliation_ref is None:  # the provider gave no reference (e.g. Shippo timeout):
            raise                           # escalate to manual review, never retry blindly
        purchase = shipping.get_purchase(exc.reconciliation_ref)  # reconcile; never retry blindly
    print(purchase.status, purchase.documents[0].media_type)    # fake label = test artifact

with TrackingClient.from_dsn("fake://default") as tracking:
    snapshot = tracking.get_status(purchase.tracking[0])
    print(snapshot.status, [e.provider_status_code for e in snapshot.events])


async def main() -> None:                                   # same API, async flavour
    async with ShippingClient.from_dsn("fake://default") as shipping:
        result = await shipping.aquote(request)
        print(result.outcome, len(result.quotes))

asyncio.run(main())
```
<!-- quickstart:end -->

A quote is bound to the exact request through `request.fingerprint()`, which hashes every field except
`metadata`, decimals included as written (`12.5` and `12.50` differ). Store the request as JSON
(`request.model_dump_json()`) between quoting and purchasing: rebuilding it from database columns that
normalize decimals produces another fingerprint, and the purchase is refused with `QuoteMismatch`.

## Supported operations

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

## Documentation

The full documentation is on Read the Docs. Read
[Errors and lifecycles](https://django-anyshipping.readthedocs.io/en/latest/errors.html) and
[Idempotency and reconciliation](https://django-anyshipping.readthedocs.io/en/latest/idempotency.html)
before buying anything: providers do not deduplicate purchases, so **idempotency is the host's job**.

- [DSN and settings](https://django-anyshipping.readthedocs.io/en/latest/configuration.html)
- [Django](https://django-anyshipping.readthedocs.io/en/latest/django.html): settings, clients, system checks,
  Django Tasks
- [Tracking webhooks](https://django-anyshipping.readthedocs.io/en/latest/webhooks.html) (Ship24)
- [Writing a plugin](https://django-anyshipping.readthedocs.io/en/latest/plugins.html)
- Providers: [EasyPost](https://django-anyshipping.readthedocs.io/en/latest/providers/easypost.html),
  [Shippo](https://django-anyshipping.readthedocs.io/en/latest/providers/shippo.html),
  [Ship24](https://django-anyshipping.readthedocs.io/en/latest/providers/ship24.html)
- [Limitations and responsibilities](https://django-anyshipping.readthedocs.io/en/latest/limitations.html)
- [API reference](https://django-anyshipping.readthedocs.io/en/latest/reference/index.html)
- [Development and tests](https://django-anyshipping.readthedocs.io/en/latest/development.html)

## Releases

See the [changelog](https://django-anyshipping.readthedocs.io/en/latest/changelog.html) and the
[release process](https://django-anyshipping.readthedocs.io/en/latest/releasing.html).

## License

MIT (see `LICENSE`). Not affiliated with EasyPost, Shippo, Ship24 or Karrio.
