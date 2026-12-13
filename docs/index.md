# anyshipping

A small, typed, provider-independent Python interface for ordinary, lawful parcel shipping: configure
provider accounts with DSN-like strings, request quotes, **explicitly** select one, purchase it once,
retrieve documents, and follow shipment status, using either **sync or async** APIs, with an optional thin
**Django** integration.

:::{note}
Status: **alpha**; public APIs may still change. Only the EasyPost adapter has been validated against a
provider (EasyPost test mode); see [Known limitations](limitations.md).
:::

- Framework-independent core: Pydantic v2 models, `Decimal` money, grams/millimetres, typed errors.
- Sync **and native async** (`quote` / `aquote`, …). Each provider is implemented once, as sans-I/O flows
  driven by `httpx.Client` or `httpx.AsyncClient`.
- Built-ins:
  - `fake` (deterministic, in-memory);
  - `easypost` (fixture-tested and validated against EasyPost test mode);
  - `shippo` (experimental, fixture-only);
  - tracking: `fake` and `ship24` (read-only).
- Plugins through standard entry points, plus a reusable conformance suite for plugin authors.
- Migration helpers for **Karrio** users ([guide](migrating-from-karrio.md)).

New here? [Install](installation.md) the package, then run the [quickstart](quickstart.md): it works
offline, with the fake backend.

```{toctree}
:caption: User guide
:maxdepth: 2
:hidden:

installation
quickstart
configuration
backends
errors
idempotency
django
webhooks
plugins
limitations
```

```{toctree}
:caption: Providers
:maxdepth: 1
:hidden:

providers/easypost
providers/shippo
providers/ship24
migrating-from-karrio
```

```{toctree}
:caption: Reference
:maxdepth: 2
:hidden:

reference/index
```

```{toctree}
:caption: Project
:maxdepth: 1
:hidden:

architecture
adr/0001-provider-abstraction
adr/0002-sync-async-and-django-tasks
development
releasing
changelog
```
